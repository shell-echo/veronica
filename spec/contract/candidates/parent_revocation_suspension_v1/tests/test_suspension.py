"""Actual CT33 revocation and original CT58/06 protective parent transition."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate_suspension as v
import fixtures as f


class SuspensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The complete native CT97 fork/revocation prefix is built only once.
        cls.cached = f.fixture()

    def case(self):
        return v.clone(self.cached['model'])

    def rejected(self, model, event, code=None):
        before = model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            model.apply(event)
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)

    def dispatch_case(self, identity):
        model = self.case()
        resource = model._source._resource_bootstrap
        cfg = {key: copy.deepcopy(resource['config'][key]) for key in
               ('lineage', 'scope', 'actor', 'capability', 'profile', 'provider',
                'configuration', 'purpose')}
        cfg.update(family='platform', operation=copy.deepcopy(resource['config']['subject']),
                   payload=copy.deepcopy(resource['intent']), external_idempotency=None)
        builder = f.original.resource.d.Builder(cfg)
        original = v.g.r.Model(resource['config'], resource['history'])
        original_proof = original.proof()
        self.assertTrue(original.check_use(original_proof)['lease_use_conformant'])
        positive = builder.envelope(idempotency=identity + '-before-revoke', now=10)
        positive['guards'][-1] = original.dispatch_guard(
            builder.m, positive['request'], positive['guards'][-1]['ref']['revision'], original_proof)
        positive['payload_digest'] = v.g.r.d.payload_digest(
            builder.m.config_digest, positive['request'], positive['guards'])
        before_result = original.dispatch(builder.m, positive, original_proof)
        self.assertEqual(before_result['consumer_result']['attempt'], builder.m._attempts[-1])
        self.assertEqual(builder.m.knowledge()['outcome']['disposition'], 'possibly_dispatched')
        event = f.event(model, identity=identity)
        self.assertEqual(model.apply(event)['native']['path'], 'A')
        negative = builder.envelope(idempotency=identity + '-after-revoke', now=11)
        revoked = model._source._resource
        negative['guards'][-1] = revoked.dispatch_guard(
            builder.m, negative['request'], negative['guards'][-1]['ref']['revision'], revoked.proof())
        negative['payload_digest'] = v.g.r.d.payload_digest(
            builder.m.config_digest, negative['request'], negative['guards'])
        self.assertFalse(negative['guards'][-1]['payload']['allowed'])
        return model, builder, positive, negative

    def test_real_revocation_native_suspend_and_capacity(self):
        model = self.case(); event = f.event(model, identity='ct98-native-suspend')
        before = model.execution(); calls = []
        ct58, ct06 = v.n.Model.apply, v.e.Machine.apply
        def ct58_call(owner, raw):
            if raw['kind'] == 'transition': calls.append(('ct58', raw['execution']['request']['idempotency']))
            return ct58(owner, raw)
        def ct06_call(owner, raw): calls.append(('ct06', raw['request']['idempotency'])); return ct06(owner, raw)
        with patch.object(v.n.Model, 'apply', ct58_call), patch.object(v.e.Machine, 'apply', ct06_call):
            result = model.apply(event)
        identity = event['transition']['execution']['request']['idempotency']
        self.assertEqual(calls.count(('ct58', identity)), 1)
        self.assertEqual(calls.count(('ct06', identity)), 1)
        self.assertFalse(result['historical_replay'])
        self.assertEqual(result['native']['path'], 'A')
        self.assertIsNotNone(result['mapping'])
        self.assertFalse(any(result['grants'].values()))
        after = model.execution(); cfg = model._source._bootstrap['parent']['source']['config']
        root = cfg['parent']; mapping = result['mapping']
        self.assertEqual(after['runs'][root]['phase'], 'suspending')
        preserved = copy.deepcopy(before['runs'][root]); preserved['phase'] = 'suspending'
        preserved['generation'] = str(int(before['current']['run:' + root]['revision']) + 1)
        self.assertEqual(after['runs'][root], preserved)
        self.assertEqual((after['runs']['child'], after['workorder']),
                         (before['runs']['child'], before['workorder']))
        self.assertEqual(len(after['history']), len(before['history']) + 1)
        self.assertEqual(result['native']['successors'], [mapping['successor']])
        self.assertEqual(after['current']['run:' + root], mapping['successor'])
        row = next(x for x in after['history'] if x['ref'] == mapping['successor'])
        self.assertEqual(row['payload']['predecessor'], mapping['witness']['parent'])
        self.assertEqual(row['payload']['decision'], mapping['decision'])
        self.assertEqual(row['payload']['inputs'], event['transition']['execution']['decision']['inputs'])
        self.assertEqual(row['payload']['inputs'].count(mapping['proof']), 1)
        self.assertEqual(model._source._resource.knowledge()['decision']['state'], 'revoked')
        with self.assertRaises(v.g.r.Rejection):
            model._source._resource.check_use(model._source._anchor['payload']['proof'])
        self.assertEqual(len(model._parts()), 78)
        self.assertLessEqual(sum(v.p.bounded(x, v.MAX_STATE, owned=True) for x in model._parts()), v.MAX_STATE)

    def test_real_old_owner_fencing_provenance_remains_unresolved(self):
        model = self.case(); event = f.event(model, identity='ct106-provenance')
        result = model.apply(event)
        self.assertEqual(result['native']['path'], 'A')
        identity = event['transition']['execution']['request']['idempotency']
        before = model.snapshot(); raw = f.construction(model)
        src = model._source; owner = src._resource; state = model.execution()
        cfg = raw['source']['parent']['source']['config']; root = cfg['parent']
        mapping = result['mapping']; parent = state['runs'][root]
        activation = src._activation; anchor = src._anchor
        knowledge = owner.knowledge(); current_proof = owner.proof()
        revocation = dict(ref=knowledge['current'], payload=knowledge['decision'])
        descendants = sorted((dict(ref=state['current']['run:' + child['id']], phase=child['phase'])
                              for child in v.e.Machine._descendants(state, root)),
                             key=lambda row: row['ref']['id'])
        self.assertEqual(state['current']['run:' + root], mapping['successor'])
        self.assertEqual(parent['fencing'], anchor['ref'])
        self.assertEqual(parent['ownership'], activation['payload']['fact']['ownership'])
        self.assertEqual(revocation['payload']['previous'], anchor['payload']['proof']['decision'])
        self.assertEqual(revocation['payload']['state'], 'revoked')
        self.assertEqual(current_proof['decision'], revocation['ref'])
        self.assertEqual(current_proof['lease'], None)
        self.assertTrue(descendants)
        self.assertTrue(all(row['phase'] in ('suspended', 'closed') for row in descendants))
        expected = dict(version='ct106.old-owner-fencing-provenance.v1',
                        inputs=v.contract_inputs(), historical_provenance=True,
                        protection_identity=identity,
                        protection_predecessor=mapping['witness']['parent'],
                        parent=dict(ref=mapping['successor'], phase=parent['phase'],
                                    ownership=parent['ownership'], fencing=parent['fencing']),
                        activation=activation['ref'],
                        resource=dict(binding=owner._binding(),
                                      intent=raw['source']['resource']['intent'],
                                      activation_proof=anchor['payload']['proof'],
                                      revocation=revocation, current_proof=current_proof,
                                      source_basis=v.g.source_basis(owner)),
                        lease_checks=dict(anchored=dict(accepted=False, reason='stale-lease-proof'),
                                          current=dict(accepted=False, reason='lease-not-positive')),
                        descendants=descendants, descendants_quiescent=True,
                        status='unresolved', old_owner_fenced_proof=None,
                        unresolved=['physical_execution_owner_fencing',
                                    'protected_write_boundary_coverage',
                                    'complete_lease_collection', 'checkpoint_source_cut'],
                        grants=v.NO_GRANTS)
        calls = []; native_check = v.g.r.Model.check_use
        def observed_check(resource_owner, proof):
            try:
                return native_check(resource_owner, proof)
            except v.g.r.Rejection as error:
                calls.append((copy.deepcopy(proof), error.code))
                raise
        with patch.object(v.g.r.Model, 'check_use', observed_check):
            report = model.fencing_provenance(identity)
        self.assertEqual(calls, [(anchor['payload']['proof'], 'stale-lease-proof'),
                                 (current_proof, 'lease-not-positive')])
        self.assertEqual(report, expected)
        self.assertEqual(model.snapshot(), before)
        report['parent']['ref']['id'] = 'foreign'
        report['resource']['binding']['resource']['id'] = 'foreign'
        report['descendants'][0]['ref']['id'] = 'foreign'
        report['unresolved'].clear(); report['grants']['physical_owner_fenced'] = True
        self.assertEqual(model.fencing_provenance(identity), expected)
        self.assertEqual(model.snapshot(), before)

    def test_real_owner_bound_native_dispatch_denial_and_reconstruction(self):
        identity = 'ct107-dispatch-denial'
        model, builder, positive, negative = self.dispatch_case(identity)
        consumer = builder.m; source = model._source._resource
        provenance = model.fencing_provenance(identity)
        state = model.execution(); cfg = model._source._bootstrap['parent']['source']['config']
        parent = state['runs'][cfg['parent']]
        claim = dict(parent=state['current']['run:' + cfg['parent']],
                     ownership=parent['ownership'], fencing=parent['fencing'])
        self.assertEqual(claim, dict(parent=provenance['parent']['ref'],
                                     ownership=provenance['parent']['ownership'],
                                     fencing=provenance['parent']['fencing']))
        self.assertEqual(claim['fencing'], model._source._anchor['ref'])
        self.assertEqual(consumer.config['operation'], source.config['subject'])
        self.assertEqual(v.g.r.c.digest(consumer.config['payload']), source.config['payload_digest'])
        self.assertEqual(consumer.config['payload'], model._source._resource_bootstrap['intent'])
        self.assertEqual(consumer.config['family'], 'platform')
        self.assertEqual(consumer.config['external_idempotency'], None)
        self.assertEqual(consumer.history(), [positive])
        native_before, source_before = consumer.snapshot(), model.snapshot()
        original_dispatch, original_apply = v.g.r.Model.dispatch, v.g.r.d.Model.apply
        calls = []
        def actual_dispatch(resource_owner, native_owner, envelope, proof, **kwargs):
            calls.append(('ct33', copy.deepcopy(envelope['request']['idempotency'])))
            return original_dispatch(resource_owner, native_owner, envelope, proof, **kwargs)
        def actual_apply(native_owner, envelope, **kwargs):
            calls.append(('ct32', copy.deepcopy(envelope['request']['idempotency'])))
            return original_apply(native_owner, envelope, **kwargs)
        with patch.object(v.g.r.Model, 'dispatch', actual_dispatch), \
             patch.object(v.g.r.d.Model, 'apply', actual_apply):
            receipt = model.fenced_dispatch(identity, claim, consumer, negative)
        self.assertEqual(calls, [('ct33', negative['request']['idempotency']),
                                 ('ct32', negative['request']['idempotency'])])
        self.assertEqual(consumer.snapshot(), native_before)
        self.assertEqual(model.snapshot(), source_before)
        self.assertEqual(len(consumer._attempts), 1)
        self.assertEqual(consumer.knowledge()['outcome']['disposition'], 'possibly_dispatched')
        body = dict(version='ct107.owner-bound-dispatch-denial.v1', inputs=v.contract_inputs(),
                    historical_provenance=True, protection_identity=identity, owner=claim,
                    activation=model._source._activation['ref'], resource=provenance['resource'],
                    write_scope=consumer._binding(),
                    consumer_basis=dict(config=consumer.config_digest,
                                        history=v.p.journal_digest([positive])),
                    command_digest=v.g.r.d.command_digest(consumer.config_digest, negative['request']),
                    envelope_digest=v.p.journal_digest(negative), lease_guard=negative['guards'][-1],
                    native_rejection=dict(owner=v.g.r.d.OWNER, layer='semantic', code='predicate-denied'),
                    no_new_attempt=True, status='scope-denied', old_owner_fenced_proof=None,
                    unresolved=provenance['unresolved'], grants=v.NO_GRANTS)
        expected = dict(body, evidence_digest=v.p.journal_digest(body))
        self.assertEqual(receipt, expected)
        self.assertFalse(any(receipt['grants'].values()))
        self.assertEqual(model.fenced_dispatch(identity, claim, consumer, negative), expected)
        receipt['owner']['parent']['id'] = 'foreign'
        receipt['write_scope']['operation']['id'] = 'foreign'
        receipt['resource']['current_proof']['decision']['id'] = 'foreign'
        receipt['unresolved'].clear(); receipt['grants']['physical_owner_fenced'] = True
        self.assertEqual(model.fenced_dispatch(identity, claim, consumer, negative), expected)
        self.assertEqual((consumer.snapshot(), model.snapshot()), (native_before, source_before))

        restored = v.Model(**f.construction(model))
        restored_consumer = v.g.r.d.Model(copy.deepcopy(consumer.config), consumer.history())
        self.assertEqual(restored.snapshot(), model.snapshot())
        self.assertEqual(restored_consumer.snapshot(), native_before)
        self.assertEqual(restored.fenced_dispatch(identity, claim, restored_consumer, negative), expected)
        self.assertEqual(restored_consumer.snapshot(), native_before)

    def test_fenced_dispatch_rejects_unrelated_failures_without_receipt(self):
        identity = 'ct107-fail-closed'
        model, builder, positive, negative = self.dispatch_case(identity)
        consumer = builder.m; revoked = model._source._resource
        provenance = model.fencing_provenance(identity)
        claim = dict(parent=provenance['parent']['ref'],
                     ownership=provenance['parent']['ownership'],
                     fencing=provenance['parent']['fencing'])
        source_before, native_before = model.snapshot(), consumer.snapshot()
        source_parts_before = copy.deepcopy(model._parts())

        def rejected(owner=model, binding=claim, dispatch=consumer, envelope=negative, code=None):
            with self.assertRaises(v.ERRORS) as caught:
                owner.fenced_dispatch(identity, binding, dispatch, envelope)
            if code is not None: self.assertEqual(caught.exception.code, code)
            self.assertEqual(model._parts(), source_parts_before)
            self.assertEqual(consumer.snapshot(), native_before)

        for value in (None, 7, 'ct107-unissued'):
            with self.subTest(missing=value):
                with self.assertRaises(v.ERRORS) as caught:
                    model.fenced_dispatch(value, claim, consumer, negative)
                self.assertEqual(caught.exception.code, 'unresolved-protection')
                self.assertEqual(model._parts(), source_parts_before)
                self.assertEqual(consumer.snapshot(), native_before)
        denied = self.case(); denied_event = f.event(denied, identity='ct107-B-only', handling='unresolved')
        self.assertEqual(denied.apply(denied_event)['native']['path'], 'B')
        with self.assertRaises(v.ERRORS) as caught:
            denied.fenced_dispatch('ct107-B-only', claim, consumer, negative)
        self.assertEqual(caught.exception.code, 'unresolved-protection')

        for field in ('parent', 'ownership', 'fencing'):
            with self.subTest(owner_field=field):
                wrong = copy.deepcopy(claim)
                if field == 'ownership': wrong[field] = '999'
                else: wrong[field]['id'] = 'foreign'
                rejected(binding=wrong, code='protection-dispatch-owner')
        wrong = copy.deepcopy(negative); wrong['request']['operation'] = 'observe'
        rejected(envelope=wrong, code='protection-dispatch-operation')
        consumer.schemas.check(positive, 'envelope')
        rejected(envelope=positive, code='protection-dispatch-fresh-request')

        def reseal(envelope):
            envelope['payload_digest'] = v.g.r.d.payload_digest(
                consumer.config_digest, envelope['request'], envelope['guards'])
            return envelope
        for mode in ('denied', 'expired'):
            with self.subTest(independent_guard=mode):
                wrong = copy.deepcopy(negative); row = wrong['guards'][0]
                body = copy.deepcopy(row['payload'])
                if mode == 'denied': body['allowed'] = False
                else: body['expires_at'] = wrong['request']['now']
                wrong['guards'][0] = v.g.r.c.record(
                    'dispatch-guard', row['ref']['id'], body, row['ref']['revision'])
                consumer.schemas.check(reseal(wrong), 'envelope')
                rejected(envelope=wrong, code='protection-dispatch-other-guards' if mode == 'denied'
                         else 'protection-dispatch-denial-mismatch')

        stale = copy.deepcopy(negative)
        original = v.g.r.Model(model._source._resource_bootstrap['config'],
                               model._source._resource_bootstrap['history'])
        stale['guards'][-1] = original.dispatch_guard(
            consumer, stale['request'], stale['guards'][-1]['ref']['revision'], original.proof())
        rejected(envelope=reseal(stale), code='protection-dispatch-denial-mismatch')
        for mode in ('cas', 'clock'):
            with self.subTest(native_order=mode):
                wrong = copy.deepcopy(negative)
                if mode == 'cas': wrong['request']['expected'] = None
                else: wrong['request']['now'] = 9
                command = v.g.r.d.command_digest(consumer.config_digest, wrong['request'])
                for index, row in enumerate(wrong['guards'][:-1]):
                    body = dict(row['payload'], command=command)
                    wrong['guards'][index] = v.g.r.c.record(
                        'dispatch-guard', row['ref']['id'], body, row['ref']['revision'])
                wrong['guards'][-1] = revoked.dispatch_guard(
                    consumer, wrong['request'], wrong['guards'][-1]['ref']['revision'], revoked.proof())
                rejected(envelope=reseal(wrong), code='protection-dispatch-denial-mismatch')

        for field in ('operation', 'payload', 'scope-actor', 'capability', 'profile', 'provider',
                      'configuration', 'purpose'):
            with self.subTest(foreign_binding=field):
                cfg = copy.deepcopy(consumer.config)
                if field == 'operation':
                    cfg[field] = f.original.resource.ext('platform-technical-operation', 'foreign')
                elif field == 'payload': cfg[field]['run'] = 'foreign'
                elif field == 'scope-actor':
                    actor = f.original.resource.d.t.a.actor('two')
                    cfg['actor'] = actor; cfg['scope'] = dict(actor, kind='principal')
                elif field in ('capability', 'profile', 'provider', 'configuration'):
                    kind = {'capability': 'port', 'profile': 'profile', 'provider': 'provider-binding',
                            'configuration': 'configuration'}[field]
                    cfg[field] = f.original.resource.ext(kind, 'foreign')
                else: cfg[field] = 'foreign purpose'
                foreign = f.original.resource.d.Builder(cfg)
                other = foreign.envelope(idempotency='ct107-foreign-' + field)
                before = foreign.m.snapshot()
                with self.assertRaises(v.ERRORS) as caught:
                    model.fenced_dispatch(identity, claim, foreign.m, other)
                self.assertEqual(caught.exception.code, 'protection-dispatch-denial-mismatch')
                self.assertEqual(foreign.m.snapshot(), before)
                self.assertEqual(model._parts(), source_parts_before)
                self.assertEqual(consumer.snapshot(), native_before)

        damaged = v.clone(model); damaged._sealed[0] = None
        with self.assertRaises(v.ERRORS): damaged.fenced_dispatch(identity, claim, consumer, negative)
        corrupted = v.g.r.d.Model(copy.deepcopy(consumer.config), consumer.history())
        corrupted._head = None
        with self.assertRaises(v.ERRORS): model.fenced_dispatch(identity, claim, corrupted, negative)
        mutated = v.g.r.d.Model(copy.deepcopy(consumer.config), consumer.history())
        def mutate_then_deny(resource_owner, native_owner, envelope, proof):
            native_owner._head = None
            raise v.g.r.Rejection('semantic', 'predicate-denied')
        with patch.object(v.g.r.Model, 'dispatch', mutate_then_deny):
            with self.assertRaises(v.ERRORS):
                model.fenced_dispatch(identity, claim, mutated, negative)
        self.assertIsNone(mutated._head)
        self.assertEqual(consumer.snapshot(), native_before)
        rejected(dispatch=object(), code='protection-dispatch-owner-type')
        for mode, result, code in (
            ('unexpected-success', {}, 'protection-dispatch-denial-missing'),
            ('wrong-code', v.g.r.Rejection('semantic', 'foreign-denial'), 'protection-dispatch-denial-mismatch'),
            ('wrong-layer', v.g.r.Rejection('integrity', 'predicate-denied'), 'protection-dispatch-denial-mismatch')):
            with self.subTest(native=mode):
                argument = {'return_value': result} if mode == 'unexpected-success' else {'side_effect': result}
                with patch.object(v.g.r.Model, 'dispatch', **argument) as native:
                    rejected(code=code)
                native.assert_called_once()
        with patch.object(v.g.r.Model, 'dispatch', side_effect=RuntimeError('ct107-native-integrity')):
            with self.assertRaisesRegex(RuntimeError, 'ct107-native-integrity'):
                model.fenced_dispatch(identity, claim, consumer, negative)
        self.assertEqual((model.snapshot(), consumer.snapshot()), (source_before, native_before))

    def test_independent_proof_and_profiles(self):
        model = self.case(); event = f.event(model); before = model.snapshot()
        prepared = model.prepare(event['transition'])
        self.assertEqual(prepared, event['witness'])
        prepared['source'].clear()
        self.assertEqual(model.snapshot(), before)
        raw = f.construction(model)['source']
        source = v.g.Model(**copy.deepcopy(raw))
        cfg = raw['parent']['source']['config']; state = source._parent.execution()
        parent = state['runs'][cfg['parent']]; knowledge = source._resource.knowledge()
        revocation = dict(ref=knowledge['current'], payload=knowledge['decision'])
        q = event['transition']['execution']['request']
        context = raw['context']; origin = context['source']; parent_source = raw['parent']
        components = [origin['producer'], origin['consumer']['governance'],
                      origin['consumer']['safety'],
                      dict(inputs=origin['inputs'], initial=origin['history'],
                           assembly=context['assembly'], history=context['history']),
                      parent_source['source'], parent_source['authority_source'],
                      dict(inputs=parent_source['inputs'], history=parent_source['history']),
                      raw['workspace'], raw['resource'], raw['inputs'], raw['history']]
        self.assertEqual(len(components), 11)
        expected = dict(version=v.VERSION, inputs=v.contract_inputs(), request=v.e.digest(q),
                        source=[v.p.journal_digest(x) for x in components],
                        parent=state['current']['run:' + cfg['parent']], ownership=parent['ownership'],
                        activation=source._activation['ref'], anchor=source._anchor['ref'],
                        revocation=revocation, resource_proof=source._resource.proof())
        self.assertEqual(event['witness'], expected)
        self.assertEqual(revocation['payload']['previous'], source._anchor['payload']['proof']['decision'])
        self.assertEqual(revocation['payload']['operation'], 'revoke')
        self.assertEqual(revocation['payload']['state'], 'revoked')
        self.assertEqual(expected['resource_proof']['lease'], None)
        self.assertEqual(q['operation'], 'run.request-suspend')
        self.assertEqual(q['data'], {'mode': 'protective'})
        self.assertEqual((q['workorder'], q['run'], q['peer'], q['control']),
                         (cfg['workorder'], cfg['parent'], None, None))
        self.assertEqual(q['actor'], v.e.digest(cfg['actor']))
        self.assertEqual(q['lineage'], parent['lineage'])
        self.assertEqual((event['transition']['database'], event['transition']['decision'],
                          event['transition']['command']), (None, None, None))
        body = dict(role='protection', issuer='BP01', request_digest=v.e.digest(q),
                    current=True, status='satisfied')
        expected_proof = dict(ref=v.e.ref('predicate',
            'ct98:' + v.p.journal_digest([v.VERSION, expected, body]), '1', body), **body)
        self.assertEqual([x for x in event['transition']['execution']['proofs']
                          if x['role'] == 'protection'], [expected_proof])
        self.assertEqual(event['transition']['execution']['decision']['inputs'],
                         [x['ref'] for x in event['transition']['execution']['proofs']])

    def test_native_negative_and_refusal(self):
        for mode in ('handling-denied', 'handling-unresolved', 'source-denied',
                     'source-unresolved', 'decision-denied', 'decision-unknown'):
            with self.subTest(mode=mode):
                model = self.case()
                handling = 'not-satisfied' if mode == 'handling-denied' else 'unresolved' if mode == 'handling-unresolved' else 'satisfied'
                source = 'not-satisfied' if mode == 'source-denied' else 'unresolved' if mode == 'source-unresolved' else 'satisfied'
                disposition = 'refuse' if mode == 'decision-denied' else 'unknown' if mode == 'decision-unknown' else 'permit'
                event = f.event(model, identity='ct98-' + mode, handling=handling,
                                source_cuts=source, disposition=disposition)
                before = model.execution(); resource = model._source._resource.knowledge()
                result = model.apply(event)
                self.assertEqual(result['native']['path'], 'B')
                self.assertEqual(result['native']['successors'], [])
                self.assertIsNone(result['mapping'])
                self.assertEqual(model.execution(), before)
                self.assertEqual(model._source._resource.knowledge(), resource)
                self.assertEqual(model.history()[-1], event)
                self.assertIn(event['transition']['execution']['request']['idempotency'], model._execution._dispositions)
                self.assertEqual(model._mappings, {})
                self.assertFalse(any(result['grants'].values()))

    def test_fencing_provenance_rejects_missing_corrupt_and_false_native_denials(self):
        model = self.case(); event = f.event(model, identity='ct106-fail-closed')
        identity = event['transition']['execution']['request']['idempotency']
        before = model.snapshot()
        for query in (None, 7, identity, 'ct106-foreign'):
            with self.subTest(unissued=query):
                with self.assertRaises(v.ERRORS) as caught:
                    model.fencing_provenance(query)
                self.assertEqual(caught.exception.code, 'unresolved-protection')
                self.assertEqual(model.snapshot(), before)
        denied = self.case(); negative = f.event(denied, identity='ct106-B-only', handling='unresolved')
        self.assertEqual(denied.apply(negative)['native']['path'], 'B')
        denied_state = denied.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            denied.fencing_provenance('ct106-B-only')
        self.assertEqual(caught.exception.code, 'unresolved-protection')
        self.assertEqual(denied.snapshot(), denied_state)

        self.assertEqual(model.apply(event)['native']['path'], 'A')
        committed = model.snapshot(); cfg = model._source._bootstrap['parent']['source']['config']
        for mode in ('seal', 'resource-native', 'execution-native'):
            with self.subTest(corruption=mode):
                damaged = v.clone(model)
                if mode == 'seal': damaged._sealed[0] = None
                elif mode == 'resource-native': damaged._source._resource._head = None
                else: damaged._execution._machine._state['runs'][cfg['parent']]['ownership'] = '999'
                with self.assertRaises(v.ERRORS):
                    damaged.fencing_provenance(identity)
                self.assertEqual(model.snapshot(), committed)

        for mode, effect, code in (
            ('unexpected-success', dict(lease_use_conformant=True), 'protection-lease-denial-missing'),
            ('wrong-rejection', v.g.r.Rejection('semantic', 'foreign-denial'), 'protection-lease-denial-mismatch')):
            with self.subTest(native=mode):
                argument = {'return_value': effect} if mode == 'unexpected-success' else {'side_effect': effect}
                with patch.object(v.g.r.Model, 'check_use', **argument) as native:
                    with self.assertRaises(v.ERRORS) as caught:
                        model.fencing_provenance(identity)
                self.assertEqual(caught.exception.code, code)
                native.assert_called()
                self.assertEqual(model.snapshot(), committed)
        with patch.object(v.g.r.Model, 'check_use', side_effect=RuntimeError('ct106-native-integrity')):
            with self.assertRaisesRegex(RuntimeError, 'ct106-native-integrity'):
                model.fencing_provenance(identity)
        self.assertEqual(model.snapshot(), committed)

    def test_source_and_operation_profile_substitutions_reject_atomically(self):
        for mode in ('missing-revoke', 'reordered-prefix', 'positive-renew',
                     'changed-resource', 'old-activation'):
            with self.subTest(source=mode):
                raw = f.construction(self.case())
                source = raw['source']
                if mode == 'missing-revoke': source['history'].pop()
                elif mode == 'reordered-prefix': source['history'].reverse()
                elif mode == 'positive-renew':
                    resource = source['resource']
                    builder = f.original.resource.Builder(resource['config'])
                    builder.m = v.g.r.Model(resource['config'], resource['history'])
                    builder.sequence = builder.authorization_revision = 2
                    source['history'][1]['envelope'] = builder.envelope('renew')
                elif mode == 'changed-resource': source['resource']['intent']['run'] = 'foreign'
                else:
                    starts = source['parent']['source']['execution_history']
                    row = next(x for x in starts if x['request']['operation'] == 'run.activate'
                               and x['request']['run'] == source['parent']['source']['config']['parent'])
                    row['request']['data']['fencing']['id'] = 'old-fence'
                if mode in ('missing-revoke', 'reordered-prefix', 'positive-renew'):
                    native = v.g.Model(**copy.deepcopy(source))
                    self.assertEqual(native.history(), source['history'])
                    if mode == 'positive-renew':
                        self.assertEqual(native._resource.knowledge()['decision']['state'], 'renewed')
                with self.assertRaises(v.ERRORS) as caught:
                    v.Model(raw['source'], raw['inputs'], raw['history'])
                if mode == 'positive-renew':
                    self.assertEqual(caught.exception.code, 'protection-revoke-prefix')
        for mode in ('operation', 'mode', 'target', 'actor', 'lineage', 'peer', 'control',
                     'expected', 'new-authority', 'wrong-proof', 'stale-witness'):
            with self.subTest(event=mode):
                model = self.case(); event = f.event(model)
                t = event['transition']; q = t['execution']['request']
                if mode == 'operation': q['operation'] = 'run.request-stop'
                elif mode == 'mode': q['data']['mode'] = 'control'
                elif mode == 'target': q['run'] = 'child'
                elif mode == 'actor': q['actor'] = 'sha256:' + '0' * 64
                elif mode == 'lineage': q['lineage'][0] = 'sha256:' + '0' * 64
                elif mode == 'peer': q['peer'] = 'child'
                elif mode == 'control': q['control'] = v.e.ref('control', 'foreign', '1', {})
                elif mode == 'expected': q['expected'] = []
                elif mode == 'new-authority': t['database'] = {}
                elif mode == 'wrong-proof':
                    old = f.ef.oracle(q)
                    t['execution']['proofs'] = [next(x for x in old['proofs'] if x['role'] == 'protection')
                                                if x['role'] == 'protection' else x for x in t['execution']['proofs']]
                    t['execution']['decision']['inputs'] = [x['ref'] for x in t['execution']['proofs']]
                    f.ef.seal_decision(t['execution'])
                else: event['witness']['revocation']['ref']['digest'] = 'sha256:' + '0' * 64
                self.rejected(model, event)

    def test_replay_conflict_and_single_mapping(self):
        model = self.case(); event = f.event(model); result = model.apply(event)
        self.assertEqual(result['native']['path'], 'A')
        committed = model.snapshot(); replay = model.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertIsNone(replay['native'])
        self.assertIsNone(replay['mapping'])
        self.assertFalse(any(replay['grants'].values()))
        self.assertEqual(model.snapshot(), committed)
        self.assertEqual(len(model._mappings), 1)
        conflict = copy.deepcopy(event); conflict['witness']['version'] = 'foreign'
        self.rejected(model, conflict, 'protection-idempotency-conflict')
        self.assertEqual(model.snapshot(), committed)

    def test_complete_rebuild_resolve_and_corrupt_raw_journal(self):
        model = self.case(); event = f.event(model)
        identity = event['transition']['execution']['request']['idempotency']
        with self.assertRaises(v.ERRORS):
            v.resolve(f.construction(model), identity, v.contract_inputs())
        result = model.apply(event); raw = f.construction(model)
        rebuilt = v.Model(**raw)
        self.assertEqual(rebuilt.snapshot(), model.snapshot())
        report = v.resolve(raw, identity, v.contract_inputs())
        self.assertEqual(report['mapping'], result['mapping'])
        self.assertEqual(report['old_owner_fencing'], rebuilt.fencing_provenance(identity))
        self.assertTrue(report['historical_provenance'])
        self.assertTrue(report['unknown_execution_attempt_assignment'])
        self.assertTrue(report['unknown_lease_collection'])
        self.assertIsNone(report['source_bundle'])
        self.assertIsNone(report['projection'])
        self.assertFalse(any(report['grants'].values()))
        for mode in ('missing', 'duplicate', 'changed', 'source-reordered', 'input-drift'):
            with self.subTest(mode=mode):
                altered = copy.deepcopy(raw)
                if mode == 'missing': altered['history'].clear()
                elif mode == 'duplicate': altered['history'].append(copy.deepcopy(altered['history'][-1]))
                elif mode == 'changed': altered['history'][-1]['witness']['version'] = 'foreign'
                elif mode == 'source-reordered': altered['source']['history'].reverse()
                else: altered['inputs']['revision'] += '-foreign'
                with self.assertRaises(v.ERRORS): v.resolve(altered, identity, v.contract_inputs())

    def test_before_after_commit_crash_windows(self):
        for point, committed in (('before_commit', False), ('after_commit', True)):
            with self.subTest(point=point):
                model = self.case(); event = f.event(model); before = model.snapshot()
                with self.assertRaises(v.SimulatedCrash) as caught:
                    model.apply(event, fail_at=point)
                self.assertIs(caught.exception.committed, committed)
                if committed:
                    self.assertEqual(len(model._mappings), 1)
                    self.assertEqual(model.execution()['runs']['root']['phase'], 'suspending')
                    self.assertTrue(model.apply(event)['historical_replay'])
                    self.assertEqual(v.Model(**f.construction(model)).snapshot(), model.snapshot())
                else:
                    self.assertEqual(model.snapshot(), before)
                    self.assertEqual(model.execution()['runs']['root']['phase'], 'waiting')
                    self.assertEqual(model._mappings, {})

    def test_alias_seal_json_expansion_and_aggregate_limit(self):
        model = self.case(); event = f.event(model); before = model.snapshot()
        raw = f.construction(model); prepared = model.prepare(event['transition'])
        prepared['source'].clear(); raw['source']['history'].clear()
        model.history().clear(); model.snapshot().clear()
        self.assertEqual(model.snapshot(), before)
        for mode in ('object', 'cycle', 'deep', 'nodes', 'expanded', 'string'):
            with self.subTest(mode=mode):
                bad = copy.deepcopy(event)
                if mode == 'object': bad['extra'] = object()
                elif mode == 'cycle': bad['extra'] = bad
                elif mode == 'deep':
                    root = []; leaf = root
                    for _ in range(v.p.MAX_DEPTH + 2):
                        child = []; leaf.append(child); leaf = child
                    bad['extra'] = root
                elif mode == 'nodes': bad['extra'] = [0] * (v.p.MAX_NODES + 1)
                elif mode == 'expanded': bad['extra'] = ['x' * 1024] * 3000
                else: bad['extra'] = 'x' * (v.p.MAX_STRING + 1)
                self.rejected(model, bad)
        oversized = ['x' * 2048] * 230
        self.assertLess(v.p.bounded(oversized, v.MAX_STATE, owned=True), v.MAX_STATE)
        with self.assertRaises(v.ERRORS): v.bound([oversized] * 78)
        damaged = v.clone(model); damaged._sealed[0] = None
        with self.assertRaises(v.ERRORS): damaged.snapshot()
        damaged = v.clone(model); damaged._source._resource._history.clear()
        with self.assertRaises(v.ERRORS): damaged.snapshot()
        damaged = v.clone(model); damaged._execution._machine._dispositions.clear()
        with self.assertRaises(v.ERRORS): damaged.snapshot()
        self.assertEqual(model.snapshot(), before)
