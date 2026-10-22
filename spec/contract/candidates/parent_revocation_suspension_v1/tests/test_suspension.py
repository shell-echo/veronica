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

    def _ct108_envelope(self, builder, resource, operation, *, evidence, **fields):
        """Build a native command, replacing only its Lease guard with CT33's current one."""
        envelope = builder.envelope(operation, evidence=evidence, **fields)
        envelope['guards'][-1] = resource.dispatch_guard(
            builder.m, envelope['request'], envelope['guards'][-1]['ref']['revision'], resource.proof())
        envelope['payload_digest'] = v.g.r.d.payload_digest(
            builder.m.config_digest, envelope['request'], envelope['guards'])
        builder.m.schemas.check(envelope, 'envelope')
        return envelope

    def _ct108_claim(self, model, identity):
        provenance = model.fencing_provenance(identity)
        parent = provenance['parent']
        return provenance, dict(parent=parent['ref'], ownership=parent['ownership'],
                                fencing=parent['fencing'])

    def _ct112_workspace_merge(self, model, identity='ct112-merge'):
        """Use the actual fork row and its native database for one candidate merge."""
        source = model._source; native = source._workspace
        fork = source._fork['envelope']; head = source._fork['result']['head']
        row = next(record for record in native._records if record['ref'] == head)
        ws = f.original.joint.ws
        builder = ws.Builder()
        builder.records = copy.deepcopy(fork['database']['records']) + [copy.deepcopy(row)]
        builder.current = copy.deepcopy(fork['database']['current']) + [copy.deepcopy(head)]
        origin = native._heads['a']
        origin_row = next(record for record in builder.records if record['ref'] == origin)
        contributed = origin_row['payload']['cut']; target_cut = row['payload']['cut']
        target_row = next(record for record in builder.records if record['ref'] == target_cut)
        contribution_row = next(record for record in builder.records if record['ref'] == contributed)
        sources = copy.deepcopy(target_row['payload']['sources'])
        sources.extend(ref for ref in contribution_row['payload']['sources'] if ref not in sources)
        result_cut = builder.add('cut', 'ct112-result-cut',
                                 dict(lineage=copy.deepcopy(row['payload']['lineage']), sources=sources))
        builder.request = dict(operation='merge', idempotency=identity,
                               actor=copy.deepcopy(fork['request']['actor']),
                               purpose=fork['request']['purpose'], source=copy.deepcopy(origin),
                               target_id=head['id'], target_lineage=copy.deepcopy(row['payload']['lineage']),
                               expected=copy.deepcopy(head), contribution=copy.deepcopy(contributed),
                               result_cut=result_cut, policy=ws.ext('merge-policy'), outcome='merged')
        return builder, builder.envelope()

    def _ct113_lease_cut(self, model, provenance, ownership, envelope, holder=None):
        """Issue a separate actual CT33 cut for this one protected merge intent."""
        source = model._source
        use = dict(version='ct113.workspace-merge-use.v1', operation='workspace.merge',
                   owner=copy.deepcopy(ownership), activation=copy.deepcopy(provenance['activation']),
                   workspace=dict(head=copy.deepcopy(source._fork['result']['head']),
                       seed=v.p.journal_digest(source._bootstrap['workspace']),
                       fork=v.p.journal_digest(source._fork['envelope'])),
                   command_digest=v.p.journal_digest(envelope['request']),
                   envelope_digest=v.p.journal_digest(envelope))
        config = copy.deepcopy(source._resource_bootstrap['config'])
        config['subject'] = v.e.ref('platform-technical-operation',
                                  'ct113:workspace-merge:' + v.p.journal_digest(use), '1', use)
        config['payload_digest'] = v.e.digest(use)
        builder = f.original.resource.Builder(config)
        selected = holder if holder is not None else provenance['resource']['activation_proof']['holder']
        builder.apply('plan', holder=selected)
        builder.apply('activate', holder=selected)
        cut = dict(config=copy.deepcopy(config), history=builder.m.history(), proof=builder.m.proof())
        return cut, use, builder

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

    def test_revoked_dispatch_late_knowledge_and_reconstruction(self):
        identity = 'ct108-late-knowledge'
        model, builder, positive, _ = self.dispatch_case(identity)
        consumer = builder.m; resource = model._source._resource
        provenance, claim = self._ct108_claim(model, identity)
        original_attempts = copy.deepcopy(consumer._attempts)
        source_before = model.snapshot()
        attempt = original_attempts[0]
        first = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'callback', 'succeeded'),
            idempotency='ct108-late-success', now=12, allowed={'authorization': False})
        before_history = consumer.history(); calls = []
        native_dispatch, native_apply = v.g.r.Model.dispatch, v.g.r.d.Model.apply
        def actual_dispatch(owner, target, envelope, proof, **kwargs):
            calls.append(('ct33', envelope['request']['idempotency']))
            return native_dispatch(owner, target, envelope, proof, **kwargs)
        def actual_apply(owner, envelope, **kwargs):
            result = native_apply(owner, envelope, **kwargs)
            calls.append(('ct32', envelope['request']['idempotency'], copy.deepcopy(result)))
            return result
        with patch.object(v.g.r.Model, 'dispatch', actual_dispatch), \
             patch.object(v.g.r.d.Model, 'apply', actual_apply):
            first_receipt = model.fenced_dispatch(identity, claim, consumer, first)
        self.assertEqual(calls[:1], [('ct33', first['request']['idempotency'])])
        self.assertEqual(calls[1][:2], ('ct32', first['request']['idempotency']))
        self.assertEqual(first_receipt['native_result'], calls[1][2])
        self.assertEqual(consumer.history(), before_history + [first])
        self.assertEqual(consumer._attempts, original_attempts)
        self.assertEqual(first_receipt['knowledge'], consumer.knowledge())
        self.assertEqual(first_receipt['knowledge']['outcome']['outcome'], 'succeeded')
        self.assertEqual(first['guards'][0]['payload']['allowed'], False)
        body = dict(version='ct108.owner-bound-dispatch-knowledge.v1', inputs=v.contract_inputs(),
                    historical_provenance=True, protection_identity=identity, owner=claim,
                    activation=provenance['activation'], resource=provenance['resource'],
                    write_scope=consumer._binding(),
                    consumer_basis=dict(config=consumer.config_digest,
                                        history=v.p.journal_digest(before_history)),
                    command_digest=v.g.r.d.command_digest(consumer.config_digest, first['request']),
                    envelope_digest=v.p.journal_digest(first), lease_guard=first['guards'][-1],
                    no_new_attempt=True, old_owner_fenced_proof=None,
                    unresolved=provenance['unresolved'], grants=v.NO_GRANTS,
                    native_result=calls[1][2], knowledge=consumer.knowledge(),
                    consumer_successor=dict(config=consumer.config_digest,
                                            history=v.p.journal_digest(consumer.history())),
                    replayed=False, status='knowledge-recorded')
        self.assertEqual(first_receipt, dict(body, evidence_digest=v.p.journal_digest(body)))
        self.assertFalse(any(first_receipt['grants'].values()))
        first_receipt['knowledge']['outcome']['outcome'] = 'failed'
        first_receipt['native_result']['current']['id'] = 'foreign'
        first_receipt['resource']['binding']['resource']['id'] = 'foreign'
        first_receipt['unresolved'].clear(); first_receipt['grants']['physical_owner_fenced'] = True
        self.assertEqual(consumer.knowledge()['outcome']['outcome'], 'succeeded')
        self.assertEqual(model.snapshot(), source_before)

        conflict = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'poll', 'failed'),
            idempotency='ct108-conflicting-poll', now=13, allowed={'handling': False})
        conflict_receipt = model.fenced_dispatch(identity, claim, consumer, conflict)
        self.assertEqual(conflict_receipt['knowledge']['outcome']['outcome'], 'unknown')
        self.assertEqual(conflict_receipt['knowledge'], consumer.knowledge())
        self.assertEqual(consumer._attempts, original_attempts)

        resolution = builder.resolution(disposition='not_dispatched', outcome='failed', safe_action='retry')
        self.assertEqual(resolution['payload']['head'], consumer._head)
        self.assertEqual(resolution['payload']['observations'], consumer._observations)
        reconcile = self._ct108_envelope(
            builder, resource, 'reconcile', evidence=resolution,
            idempotency='ct108-explicit-reconciliation', now=14, allowed={'safety': False})
        reconciled = model.fenced_dispatch(identity, claim, consumer, reconcile)
        self.assertEqual(reconciled['knowledge']['outcome']['reconciliation'],
                         consumer.knowledge()['outcome']['reconciliation'])
        self.assertEqual(reconciled['knowledge']['outcome']['outcome'], 'failed')
        self.assertEqual(reconciled['knowledge']['outcome']['disposition'], 'not_dispatched')
        self.assertEqual(consumer.resolve(reconciled['knowledge']['outcome']['reconciliation'],
                                          'dispatch-reconciliation')['safe_action'], 'retry')
        denied = self._ct108_envelope(builder, resource, 'begin', evidence=None,
                                      idempotency='ct108-still-denied', now=15)
        before_denial = consumer.snapshot()
        denial = model.fenced_dispatch(identity, claim, consumer, denied)
        self.assertEqual((denial['status'], denial['native_rejection']['code']),
                         ('scope-denied', 'predicate-denied'))
        self.assertEqual(consumer.snapshot(), before_denial)

        adverse = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'callback', 'cancelled'),
            idempotency='ct108-late-adverse', now=16)
        reopened = model.fenced_dispatch(identity, claim, consumer, adverse)
        self.assertEqual(reopened['knowledge']['outcome']['outcome'], 'unknown')
        self.assertEqual(reopened['knowledge']['outcome']['reconciliation'], None)
        self.assertEqual(consumer._attempts, original_attempts)
        history_before_replay = consumer.history(); current_knowledge = consumer.knowledge()
        replay = model.fenced_dispatch(identity, claim, consumer, first)
        self.assertEqual((replay['status'], replay['replayed']), ('knowledge-replayed', True))
        self.assertEqual(replay['native_result'], calls[1][2])
        self.assertNotEqual(replay['native_result']['current'], current_knowledge['current'])
        self.assertEqual(replay['knowledge'], current_knowledge)
        self.assertEqual(replay['consumer_basis']['history'], v.p.journal_digest(history_before_replay))
        self.assertEqual(replay['consumer_successor']['history'], v.p.journal_digest(history_before_replay))
        self.assertEqual(consumer.history(), history_before_replay)
        self.assertEqual(model.snapshot(), source_before)

        restored = v.Model(**f.construction(model))
        recovered = v.g.r.d.Model(copy.deepcopy(consumer.config), history_before_replay)
        self.assertEqual((restored.snapshot(), recovered.snapshot()),
                         (source_before, consumer.snapshot()))
        self.assertEqual(restored.fenced_dispatch(identity, claim, recovered, first), replay)
        self.assertEqual(recovered.history(), history_before_replay)
        later = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'transport', 'response_lost'),
            idempotency='ct108-after-restore', now=17)
        continued = restored.fenced_dispatch(identity, claim, recovered, later)
        self.assertEqual(continued['knowledge'], recovered.knowledge())
        self.assertEqual(recovered._attempts, original_attempts)
        self.assertEqual(restored.snapshot(), source_before)

    def test_revoked_dispatch_knowledge_failures_and_atomicity(self):
        identity = 'ct108-knowledge-failures'
        model, builder, positive, _ = self.dispatch_case(identity)
        consumer = builder.m; resource = model._source._resource
        _, claim = self._ct108_claim(model, identity)
        attempt = copy.deepcopy(consumer._attempts[0])
        first = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'callback', 'succeeded'),
            idempotency='ct108-failures-success', now=12)
        model.fenced_dispatch(identity, claim, consumer, first)
        conflict = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'poll', 'failed'),
            idempotency='ct108-failures-conflict', now=13)
        model.fenced_dispatch(identity, claim, consumer, conflict)
        self.assertEqual(consumer.knowledge()['outcome']['outcome'], 'unknown')
        source_before, consumer_before = copy.deepcopy(model._parts()), consumer.snapshot()

        def rejected(envelope, *, owner=model, binding=claim, target=consumer, code=None):
            previous = target.snapshot()
            with self.assertRaises(v.ERRORS) as caught:
                owner.fenced_dispatch(identity, binding, target, envelope)
            if code is not None: self.assertEqual(caught.exception.code, code)
            self.assertEqual(target.snapshot(), previous)

        candidate = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'transport', 'accepted'),
            idempotency='ct108-failures-candidate', now=14)
        wrong_claim = copy.deepcopy(claim); wrong_claim['ownership'] = '999'
        rejected(candidate, binding=wrong_claim, code='protection-dispatch-owner')
        cfg = copy.deepcopy(consumer.config); cfg['payload']['run'] = 'foreign'
        foreign = f.original.resource.d.Builder(cfg)
        # Resource rejects the foreign native scope before that owner's command is considered.
        rejected(candidate, target=foreign.m, code='lease-subject')
        original = v.g.r.Model(model._source._resource_bootstrap['config'],
                               model._source._resource_bootstrap['history'])
        old_guard = copy.deepcopy(candidate)
        old_guard['guards'][-1] = original.dispatch_guard(
            consumer, old_guard['request'], old_guard['guards'][-1]['ref']['revision'], original.proof())
        old_guard['payload_digest'] = v.g.r.d.payload_digest(
            consumer.config_digest, old_guard['request'], old_guard['guards'])
        consumer.schemas.check(old_guard, 'envelope')
        rejected(old_guard, code='lease-source-binding')
        prior_head = consumer._replays[positive['request']['idempotency']]['result']['current']
        stale = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'transport', 'accepted'),
            idempotency='ct108-stale-CAS', expected=prior_head, now=14)
        rejected(stale, code='expected-current')
        foreign_attempt = copy.deepcopy(attempt); foreign_attempt['id'] = 'foreign'
        missing = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'transport', 'accepted'),
            attempt=foreign_attempt, idempotency='ct108-foreign-attempt', now=14)
        rejected(missing, code='attempt-missing')
        for mode, change, expected in (
            ('issuer', {'issuer': 'BP01'}, 'observation-owner'),
            ('lease', {'lease': {'generation': 99, 'token': 'foreign'}}, 'evidence-binding')):
            with self.subTest(evidence=mode):
                row = builder.evidence(attempt, 'transport', 'accepted')
                row = v.g.r.c.record('protected-observation', 'ct108-bad-' + mode,
                                     dict(row['payload'], **change))
                bad = self._ct108_envelope(builder, resource, 'observe', evidence=row,
                                           idempotency='ct108-bad-' + mode, now=14)
                rejected(bad, code=expected)
        incomplete = self._ct108_envelope(
            builder, resource, 'reconcile', evidence=builder.resolution(observations=[]),
            idempotency='ct108-incomplete-cut', now=14)
        rejected(incomplete, code='reconciliation-cut')
        changed = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'transport', 'accepted'),
            idempotency=first['request']['idempotency'], now=14)
        rejected(changed, code='idempotency-conflict')
        corrupted = v.g.r.d.Model(copy.deepcopy(consumer.config), consumer.history())
        corrupted._head = None
        with self.assertRaises(v.ERRORS): model.fenced_dispatch(identity, claim, corrupted, candidate)
        damaged = v.clone(model); damaged._sealed[0] = None
        with self.assertRaises(v.ERRORS): damaged.fenced_dispatch(identity, claim, consumer, candidate)
        with patch.object(v.g.r.Model, 'dispatch', return_value={}) as native:
            rejected(candidate, code='protection-dispatch-history')
        native.assert_called_once()

        native_dispatch = v.g.r.Model.dispatch
        lost_result_owner = v.g.r.d.Model(copy.deepcopy(consumer.config), consumer.history())
        before_lost_result = lost_result_owner.history()
        lost_attempts = copy.deepcopy(lost_result_owner._attempts)
        def commit_then_misreport(owner, dispatch_owner, envelope, proof):
            actual = native_dispatch(owner, dispatch_owner, envelope, proof)
            return dict(actual, consumer_result={})
        with patch.object(v.g.r.Model, 'dispatch', commit_then_misreport):
            with self.assertRaises(v.ERRORS) as caught:
                model.fenced_dispatch(identity, claim, lost_result_owner, candidate)
        self.assertEqual(caught.exception.code, 'protection-dispatch-result')
        self.assertEqual(lost_result_owner.history(), before_lost_result + [candidate])
        self.assertEqual(lost_result_owner._attempts, lost_attempts)
        self.assertEqual(model._parts(), source_before)
        recovered_result = model.fenced_dispatch(identity, claim, lost_result_owner, candidate)
        self.assertTrue(recovered_result['replayed'])
        self.assertEqual(recovered_result['native_result'],
                         lost_result_owner._replays[candidate['request']['idempotency']]['result'])
        self.assertEqual(lost_result_owner.history(), before_lost_result + [candidate])

        for point, committed in (('before_commit', False), ('after_commit', True)):
            with self.subTest(fault=point):
                target = v.g.r.d.Model(copy.deepcopy(consumer.config), consumer.history())
                before = target.history(); attempts = copy.deepcopy(target._attempts)
                def actual_fault(owner, dispatch_owner, envelope, proof):
                    return native_dispatch(owner, dispatch_owner, envelope, proof, fail_at=point)
                with patch.object(v.g.r.Model, 'dispatch', actual_fault):
                    with self.assertRaises(v.g.r.d.SimulatedCrash) as caught:
                        model.fenced_dispatch(identity, claim, target, candidate)
                self.assertEqual(caught.exception.committed, committed)
                self.assertEqual(target.history(), before + [candidate] if committed else before)
                self.assertEqual(target._attempts, attempts)
                if committed:
                    retry = model.fenced_dispatch(identity, claim, target, candidate)
                    self.assertTrue(retry['replayed'])
                    self.assertEqual(retry['native_result'], target._replays[candidate['request']['idempotency']]['result'])
                    self.assertEqual(target.history(), before + [candidate])
        self.assertEqual(consumer.snapshot(), consumer_before)
        self.assertEqual(model._parts(), source_before)

    def test_resolve_revoked_dispatch_knowledge_cut_without_commands(self):
        identity = 'ct109-knowledge-cut'
        model, builder, positive, _ = self.dispatch_case(identity)
        consumer = builder.m; resource = model._source._resource
        _, claim = self._ct108_claim(model, identity)
        attempt = copy.deepcopy(consumer._attempts[0])
        source_before = model.snapshot(); original_attempts = copy.deepcopy(consumer._attempts)

        success = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'callback', 'succeeded'),
            idempotency='ct109-late-success', now=12, allowed={'authorization': False})
        old_receipt = model.fenced_dispatch(identity, claim, consumer, success)
        successful_cut = consumer.history()
        conflict = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'poll', 'failed'),
            idempotency='ct109-conflict', now=13)
        model.fenced_dispatch(identity, claim, consumer, conflict)
        resolution = builder.resolution(disposition='not_dispatched', outcome='failed', safe_action='retry')
        self.assertEqual(resolution['payload']['observations'], consumer._observations)
        reconcile = self._ct108_envelope(builder, resource, 'reconcile', evidence=resolution,
                                          idempotency='ct109-reconcile', now=14)
        model.fenced_dispatch(identity, claim, consumer, reconcile)
        reconciled_cut = consumer.history()
        adverse = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'callback', 'cancelled'),
            idempotency='ct109-later-cancelled', now=15)
        model.fenced_dispatch(identity, claim, consumer, adverse)
        final_history = consumer.history(); native_before = consumer.snapshot()
        self.assertEqual(consumer._attempts, original_attempts)
        self.assertEqual(consumer.knowledge()['outcome']['outcome'], 'unknown')
        self.assertEqual(model.snapshot(), source_before)
        # A prior command receipt is deliberately not part of either raw recovery input.
        old_receipt['knowledge']['outcome']['outcome'] = 'failed'
        old_receipt['consumer_successor']['history'] = 'foreign'
        raw = f.construction(model)
        raw_dispatch = dict(config=copy.deepcopy(consumer.config), history=copy.deepcopy(final_history))
        raw_before, dispatch_before = copy.deepcopy(raw), copy.deepcopy(raw_dispatch)
        inputs = v.contract_inputs()
        base = v.resolve(raw, identity, inputs)
        native_guard = v.g.r.Model.dispatch_guard; guard_calls = []
        def actual_guard(owner, target, request, revision, proof):
            guard_calls.append((request['idempotency'], copy.deepcopy(proof)))
            return native_guard(owner, target, request, revision, proof)
        with patch.object(v.g.r.Model, 'dispatch', side_effect=AssertionError('read dispatched')), \
             patch.object(v.g.r.d.Model, 'apply', side_effect=AssertionError('read applied')), \
             patch.object(v.g.r.Model, 'dispatch_guard', actual_guard):
            report = v.resolve(raw, identity, inputs, dispatch=raw_dispatch)
        self.assertEqual(guard_calls[-1], (adverse['request']['idempotency'],
                                           base['old_owner_fencing']['resource']['current_proof']))
        self.assertEqual(report['mapping'], base['mapping'])
        self.assertEqual(report['old_owner_fencing'], base['old_owner_fencing'])
        self.assertTrue(report['historical_provenance'])
        self.assertTrue(report['unknown_execution_attempt_assignment'])
        self.assertTrue(report['unknown_lease_collection'])
        self.assertIsNone(report['source_bundle']); self.assertIsNone(report['projection'])
        self.assertFalse(any(report['grants'].values()))
        last = final_history[-1]; q = last['request']
        body = dict(base, dispatch_knowledge=dict(
            version='ct109.revoked-dispatch-knowledge-cut.v1', status='knowledge-observed',
            no_dispatch_command=True,
            consumer_basis=dict(config=consumer.config_digest,
                                history=v.p.journal_digest(final_history)),
            write_scope=consumer._binding(), knowledge=consumer.knowledge(),
            lease_guard=last['guards'][-1],
            last_command=dict(operation=q['operation'], identity=q['idempotency'],
                              command_digest=v.g.r.d.command_digest(consumer.config_digest, q),
                              envelope_digest=v.p.journal_digest(last))))
        self.assertEqual(report, dict(body, evidence_digest=v.p.journal_digest(body)))
        self.assertNotIn('native_result', report['dispatch_knowledge'])
        self.assertEqual(report['dispatch_knowledge']['knowledge']['outcome']['outcome'], 'unknown')
        self.assertEqual(report['dispatch_knowledge']['knowledge']['current'], consumer._head)
        self.assertFalse(any(report['old_owner_fencing']['grants'].values()))
        self.assertIsNone(report['old_owner_fencing']['old_owner_fenced_proof'])
        self.assertEqual(report, v.resolve(raw, identity, inputs, dispatch=raw_dispatch))
        self.assertEqual(report, v.resolve(raw, identity, inputs,
                                           dispatch=dict(config=raw_dispatch['config'],
                                                         history=tuple(final_history))))

        # Completeness is relative to the caller's explicit journal cut, not global latestness.
        early = v.resolve(raw, identity, inputs,
                          dispatch=dict(config=copy.deepcopy(consumer.config), history=successful_cut))
        reconciled = v.resolve(raw, identity, inputs,
                               dispatch=dict(config=copy.deepcopy(consumer.config), history=reconciled_cut))
        self.assertEqual(early['dispatch_knowledge']['knowledge']['outcome']['outcome'], 'succeeded')
        self.assertEqual(reconciled['dispatch_knowledge']['knowledge']['outcome']['outcome'], 'failed')
        self.assertEqual(reconciled['dispatch_knowledge']['last_command']['operation'], 'reconcile')
        self.assertEqual(reconciled['dispatch_knowledge']['lease_guard'], reconcile['guards'][-1])
        self.assertEqual(early['dispatch_knowledge']['consumer_basis']['history'],
                         v.p.journal_digest(successful_cut))
        self.assertNotEqual(early['dispatch_knowledge']['consumer_basis']['history'],
                            report['dispatch_knowledge']['consumer_basis']['history'])
        self.assertNotEqual(reconciled['evidence_digest'], report['evidence_digest'])

        report['dispatch_knowledge']['knowledge']['outcome']['outcome'] = 'succeeded'
        report['dispatch_knowledge']['write_scope']['operation']['id'] = 'foreign'
        report['old_owner_fencing']['resource']['current_proof']['decision']['id'] = 'foreign'
        report['grants']['physical_owner_fenced'] = True
        self.assertEqual(v.resolve(raw, identity, inputs, dispatch=raw_dispatch),
                         dict(body, evidence_digest=v.p.journal_digest(body)))
        restored = v.Model(**copy.deepcopy(raw))
        self.assertEqual(restored.snapshot(), source_before)
        self.assertEqual(v.resolve(f.construction(restored), identity, inputs, dispatch=raw_dispatch),
                         dict(body, evidence_digest=v.p.journal_digest(body)))
        self.assertEqual((raw, raw_dispatch), (raw_before, dispatch_before))
        self.assertEqual((model.snapshot(), consumer.snapshot()), (source_before, native_before))
        self.assertEqual(consumer._attempts, original_attempts)

    def test_resolve_dispatch_cut_rejects_foreign_or_corrupt_sources(self):
        identity = 'ct109-invalid-cut'
        model, builder, positive, _ = self.dispatch_case(identity)
        consumer = builder.m; resource = model._source._resource
        _, claim = self._ct108_claim(model, identity)
        attempt = copy.deepcopy(consumer._attempts[0])
        first = self._ct108_envelope(
            builder, resource, 'observe', evidence=builder.evidence(attempt, 'callback', 'succeeded'),
            idempotency='ct109-invalid-first', now=12)
        model.fenced_dispatch(identity, claim, consumer, first)
        raw = f.construction(model); inputs = v.contract_inputs()
        good = dict(config=copy.deepcopy(consumer.config), history=consumer.history())
        source_before, native_before = copy.deepcopy(model._parts()), consumer.snapshot()
        self.assertEqual(v.resolve(raw, identity, inputs, dispatch=good)['dispatch_knowledge']['knowledge'],
                         consumer.knowledge())

        def rejected(dispatch, *, bootstrap=raw, who=identity, supplied=inputs, code=None):
            with self.assertRaises(v.ERRORS) as caught:
                v.resolve(bootstrap, who, supplied, dispatch=dispatch)
            if code is not None: self.assertEqual(caught.exception.code, code)

        rejected(dict(good, current=consumer._head), code='protection-resolve-dispatch-source')
        rejected(dict(good, receipt={'status': 'knowledge-recorded'}),
                 code='protection-resolve-dispatch-source')
        rejected(dict(config=good['config'], history=[]), code='protection-resolve-dispatch-cut')
        rejected(dict(config=good['config'], history=[positive]), code='protection-resolve-dispatch-cut')
        malformed = copy.deepcopy(good); malformed['history'][-1]['payload_digest'] = 'sha256:' + '0' * 64
        rejected(malformed, code='payload-digest')
        dependent = copy.deepcopy(good); dependent['history'].pop(0)
        rejected(dependent)
        duplicated = copy.deepcopy(good); duplicated['history'].append(copy.deepcopy(first))
        rejected(duplicated, code='duplicate-history-command')
        reordered = copy.deepcopy(good); reordered['history'].reverse()
        rejected(reordered)
        wrong_inputs = copy.deepcopy(inputs); wrong_inputs['revision'] += '-foreign'
        rejected(good, supplied=wrong_inputs, code='protection-resolve-inputs')
        rejected(good, who='ct109-no-A', code='unresolved-protection')
        incomplete = self.case(); b_event = f.event(incomplete, identity='ct109-B-only', handling='unresolved')
        self.assertEqual(incomplete.apply(b_event)['native']['path'], 'B')
        rejected(good, bootstrap=f.construction(incomplete), who='ct109-B-only',
                 code='unresolved-protection')
        source_drift = copy.deepcopy(raw)
        source_drift['history'][-1]['witness']['version'] = 'foreign'
        rejected(good, bootstrap=source_drift)

        original = v.g.r.Model(model._source._resource_bootstrap['config'],
                               model._source._resource_bootstrap['history'])
        pre = f.original.resource.d.Builder(copy.deepcopy(consumer.config))
        pre.m = v.g.r.d.Model(copy.deepcopy(consumer.config), [positive])
        pre.guard_revision = {role: 1 for role in v.g.r.d.ROLES}
        pre_observation = pre.envelope('observe', evidence=pre.evidence(attempt, 'transport', 'accepted'),
                                       idempotency='ct109-pre-revoke', now=11)
        pre_observation['guards'][-1] = original.dispatch_guard(
            pre.m, pre_observation['request'], pre_observation['guards'][-1]['ref']['revision'], original.proof())
        pre_observation['payload_digest'] = v.g.r.d.payload_digest(
            pre.m.config_digest, pre_observation['request'], pre_observation['guards'])
        original.dispatch(pre.m, pre_observation, original.proof())
        rejected(dict(config=pre.m.config, history=pre.m.history()),
                 code='protection-resolve-dispatch-lease')

        for field in ('operation', 'payload', 'scope'):
            with self.subTest(foreign=field):
                cfg = copy.deepcopy(consumer.config)
                if field == 'operation':
                    cfg['operation'] = f.original.resource.ext('platform-technical-operation', 'foreign')
                elif field == 'payload': cfg['payload']['run'] = 'foreign'
                else:
                    cfg['actor'] = f.original.resource.d.t.a.actor('two')
                    cfg['scope'] = dict(cfg['actor'], kind='principal')
                foreign = f.original.resource.d.Builder(cfg)
                foreign.apply(idempotency='ct109-foreign-begin-' + field)
                foreign.observe('transport', 'accepted')
                rejected(dict(config=cfg, history=foreign.m.history()),
                         code='lease-use-binding' if field == 'scope' else 'lease-subject')

        # These are native-valid protected fixture guards, not an asserted CT33 producer.
        for generation, token in ((resource.proof()['generation'], 'foreign-token'),
                                  (resource.proof()['generation'] + 1, 'future-token')):
            with self.subTest(native_guard=(generation, token)):
                divergent = f.original.resource.d.Builder(copy.deepcopy(consumer.config))
                divergent.m = v.g.r.d.Model(copy.deepcopy(consumer.config), [positive])
                divergent.guard_revision = {role: 1 for role in v.g.r.d.ROLES}
                envelope = divergent.envelope(
                    'observe', evidence=divergent.evidence(attempt, 'transport', 'accepted'),
                    idempotency='ct109-divergent-' + token, now=11,
                    guard_changes={'lease': {'generation': generation, 'token': token}})
                divergent.m.apply(envelope)
                rejected(dict(config=divergent.m.config, history=divergent.m.history()),
                         code='protection-resolve-dispatch-lease')
        self.assertEqual((model._parts(), consumer.snapshot()), (source_before, native_before))
        self.assertEqual((raw, good['history']), (f.construction(model), consumer.history()))

    def test_resolve_complete_journal_resource_compatibility(self):
        identity = 'ct110-complete-journal'
        model, builder, positive, _ = self.dispatch_case(identity)
        consumer = builder.m; current = model._source._resource
        anchored = v.g.r.Model(model._source._resource_bootstrap['config'],
                               model._source._resource_bootstrap['history'])
        _, claim = self._ct108_claim(model, identity)
        attempt = copy.deepcopy(consumer._attempts[0])
        original_attempts = copy.deepcopy(consumer._attempts)

        old_success = self._ct108_envelope(
            builder, anchored, 'observe', evidence=builder.evidence(attempt, 'callback', 'succeeded'),
            idempotency='ct110-old-success', now=11)
        anchored.dispatch(consumer, old_success, anchored.proof())
        old_conflict = self._ct108_envelope(
            builder, anchored, 'observe', evidence=builder.evidence(attempt, 'poll', 'failed'),
            idempotency='ct110-old-conflict', now=12)
        anchored.dispatch(consumer, old_conflict, anchored.proof())
        self.assertEqual(consumer.knowledge()['outcome']['outcome'], 'unknown')
        old_resolution = self._ct108_envelope(
            builder, anchored, 'reconcile',
            evidence=builder.resolution(disposition='not_dispatched', outcome='failed', safe_action='retry'),
            idempotency='ct110-old-reconcile', now=13)
        anchored.dispatch(consumer, old_resolution, anchored.proof())
        self.assertEqual(consumer.knowledge()['outcome']['outcome'], 'failed')

        late = self._ct108_envelope(
            builder, current, 'observe', evidence=builder.evidence(attempt, 'callback', 'cancelled'),
            idempotency='ct110-current-adverse', now=14)
        model.fenced_dispatch(identity, claim, consumer, late)
        latest = self._ct108_envelope(
            builder, current, 'observe', evidence=builder.evidence(attempt, 'transport', 'response_lost'),
            idempotency='ct110-current-latest', now=15)
        model.fenced_dispatch(identity, claim, consumer, latest)
        self.assertEqual(consumer.knowledge()['outcome']['outcome'], 'unknown')
        history = consumer.history(); self.assertEqual(len(history), 6)
        source_before, native_before = model.snapshot(), consumer.snapshot()
        raw = f.construction(model)
        supplied = dict(config=copy.deepcopy(consumer.config), history=copy.deepcopy(history))
        raw_before, supplied_before = copy.deepcopy(raw), copy.deepcopy(supplied)
        anchored_ref, current_ref = anchored.proof()['decision'], current.proof()['decision']
        expected_calls = [(row['request']['idempotency'], anchored_ref if index < 4 else current_ref)
                          for index, row in enumerate(history)]
        native_guard = v.g.r.Model.dispatch_guard; calls = []
        def actual_guard(owner, target, request, revision, proof):
            calls.append((request['idempotency'], copy.deepcopy(proof['decision'])))
            return native_guard(owner, target, request, revision, proof)
        with patch.object(v.g.r.Model, 'dispatch', side_effect=AssertionError('read dispatched')), \
             patch.object(v.g.r.d.Model, 'apply', side_effect=AssertionError('read applied')), \
             patch.object(v.g.r.Model, 'dispatch_guard', actual_guard):
            report = v.resolve(raw, identity, v.contract_inputs(), dispatch=supplied)
        self.assertEqual(calls, expected_calls)
        self.assertEqual(report['dispatch_knowledge']['knowledge'], consumer.knowledge())
        self.assertEqual(report['dispatch_knowledge']['consumer_basis']['history'],
                         v.p.journal_digest(history))
        self.assertEqual(report['dispatch_knowledge']['last_command']['operation'], 'observe')
        self.assertEqual(set(report) - set(v.resolve(raw, identity, v.contract_inputs())),
                         {'dispatch_knowledge', 'evidence_digest'})
        self.assertTrue(report['unknown_execution_attempt_assignment'])
        self.assertTrue(report['unknown_lease_collection'])
        self.assertIsNone(report['source_bundle']); self.assertIsNone(report['projection'])
        self.assertIsNone(report['old_owner_fencing']['old_owner_fenced_proof'])
        self.assertFalse(any(report['grants'].values()))
        self.assertEqual(consumer._attempts, original_attempts)
        self.assertEqual((model.snapshot(), consumer.snapshot()), (source_before, native_before))
        self.assertEqual((raw, supplied), (raw_before, supplied_before))

    def test_resolve_rejects_hidden_resource_guard_mismatch(self):
        identity = 'ct110-hidden-guard'
        model, initial, positive, _ = self.dispatch_case(identity)
        current = model._source._resource
        anchored = v.g.r.Model(model._source._resource_bootstrap['config'],
                               model._source._resource_bootstrap['history'])
        _, claim = self._ct108_claim(model, identity)
        raw = f.construction(model); inputs = v.contract_inputs()
        source_before = model.snapshot()

        def reseal(envelope, edits, owner):
            result = copy.deepcopy(envelope); guard = result['guards'][-1]
            result['guards'][-1] = v.g.r.c.record(
                'dispatch-guard', guard['ref']['id'], dict(guard['payload'], **edits),
                guard['ref']['revision'])
            result['payload_digest'] = v.g.r.d.payload_digest(
                owner.config_digest, result['request'], result['guards'])
            owner.schemas.check(result, 'envelope')
            return result

        for variant in ('begin-interval', 'old-observe-allowed', 'current-observe-interval'):
            with self.subTest(hidden=variant):
                builder = f.original.resource.d.Builder(copy.deepcopy(initial.config))
                begin = copy.deepcopy(positive)
                if variant == 'begin-interval':
                    begin = reseal(begin, {'valid_from': 9, 'expires_at': 12}, builder.m)
                builder.m.apply(begin)
                builder.sequence = 1
                builder.guard_revision = {role: 1 for role in v.g.r.d.ROLES}
                attempt = copy.deepcopy(builder.m._attempts[0])
                if variant != 'begin-interval':
                    source = anchored if variant == 'old-observe-allowed' else current
                    hidden = self._ct108_envelope(
                        builder, source, 'observe',
                        evidence=builder.evidence(attempt, 'callback', 'succeeded'),
                        idempotency='ct110-hidden-' + variant, now=12)
                    edits = ({'allowed': False} if variant == 'old-observe-allowed' else
                             {'valid_from': 11, 'expires_at': 14})
                    hidden = reseal(hidden, edits, builder.m)
                    builder.m.apply(hidden)
                tail = self._ct108_envelope(
                    builder, current, 'observe',
                    evidence=builder.evidence(attempt, 'poll', 'failed'),
                    idempotency='ct110-correct-tail-' + variant, now=13)
                prefix = builder.m.history()
                self.assertEqual(v.g.r.d.Model(copy.deepcopy(builder.m.config), prefix).snapshot(),
                                 builder.m.snapshot())
                native_before = builder.m.snapshot()
                attempts_before = copy.deepcopy(builder.m._attempts)
                with patch.object(v.g.r.Model, 'dispatch', side_effect=AssertionError('live dispatched')) as dispatch_call, \
                     patch.object(v.g.r.d.Model, 'apply', side_effect=AssertionError('live applied')) as apply_call:
                    with self.assertRaises(v.ERRORS) as caught:
                        model.fenced_dispatch(identity, claim, builder.m, tail)
                self.assertEqual(caught.exception.code, 'protection-resolve-dispatch-lease')
                dispatch_call.assert_not_called(); apply_call.assert_not_called()
                self.assertEqual((builder.m.snapshot(), builder.m.history(), builder.m._attempts),
                                 (native_before, prefix, attempts_before))
                self.assertEqual((model.snapshot(), f.construction(model)), (source_before, raw))
                native = current.dispatch(builder.m, tail, current.proof())
                self.assertEqual(native['consumer_result']['current'], builder.m._head)
                self.assertEqual(tail['guards'][-1], current.dispatch_guard(
                    builder.m, tail['request'], tail['guards'][-1]['ref']['revision'], current.proof()))
                journal = builder.m.history()
                self.assertEqual(v.g.r.d.Model(copy.deepcopy(builder.m.config), journal).snapshot(),
                                 builder.m.snapshot())
                supplied = dict(config=copy.deepcopy(builder.m.config), history=copy.deepcopy(journal))
                supplied_before, native_before = copy.deepcopy(supplied), builder.m.snapshot()
                with self.assertRaises(v.ERRORS) as caught:
                    v.resolve(raw, identity, inputs, dispatch=supplied)
                self.assertEqual(caught.exception.code, 'protection-resolve-dispatch-lease')
                self.assertEqual((supplied, builder.m.snapshot()), (supplied_before, native_before))
                self.assertEqual(model.snapshot(), source_before)
        self.assertEqual(raw, f.construction(model))

    def test_fenced_knowledge_rejects_incompatible_replay_and_reconciliation(self):
        identity = 'ct111-incompatible-knowledge'
        model, builder, positive, _ = self.dispatch_case(identity)
        consumer = builder.m; current = model._source._resource
        anchored = v.g.r.Model(model._source._resource_bootstrap['config'],
                               model._source._resource_bootstrap['history'])
        _, claim = self._ct108_claim(model, identity)
        attempt = copy.deepcopy(consumer._attempts[0])
        old = self._ct108_envelope(
            builder, anchored, 'observe', evidence=builder.evidence(attempt, 'callback', 'succeeded'),
            idempotency='ct111-foreign-old-observe', now=11)
        guard = old['guards'][-1]
        old['guards'][-1] = v.g.r.c.record(
            'dispatch-guard', guard['ref']['id'], dict(guard['payload'], allowed=False),
            guard['ref']['revision'])
        old['payload_digest'] = v.g.r.d.payload_digest(
            consumer.config_digest, old['request'], old['guards'])
        consumer.schemas.check(old, 'envelope')
        consumer.apply(old)
        tail = self._ct108_envelope(
            builder, current, 'observe', evidence=builder.evidence(attempt, 'poll', 'failed'),
            idempotency='ct111-current-tail', now=12)
        committed = current.dispatch(consumer, tail, current.proof())
        self.assertEqual(committed['consumer_result']['current'], consumer._head)
        self.assertEqual(consumer.knowledge()['outcome']['outcome'], 'unknown')
        history = consumer.history()
        self.assertEqual(v.g.r.d.Model(copy.deepcopy(consumer.config), history).snapshot(), consumer.snapshot())
        resolution = builder.resolution(disposition='not_dispatched', outcome='failed', safe_action='retry')
        self.assertEqual(resolution['payload']['observations'], consumer._observations)
        reconcile = self._ct108_envelope(
            builder, current, 'reconcile', evidence=resolution,
            idempotency='ct111-fresh-reconcile', now=13)
        source_before, native_before = model.snapshot(), consumer.snapshot()
        attempts_before, raw_before = copy.deepcopy(consumer._attempts), f.construction(model)
        for label, envelope in (('reconcile', reconcile), ('exact-replay', tail)):
            with self.subTest(operation=label):
                disposable = v.g.r.d.Model(copy.deepcopy(consumer.config), history)
                actual = current.dispatch(disposable, envelope, current.proof())
                if label == 'reconcile':
                    self.assertEqual(disposable.history(), history + [reconcile])
                    self.assertEqual(actual['consumer_result']['current'], disposable._head)
                    self.assertEqual(disposable.knowledge()['outcome']['outcome'], 'failed')
                else:
                    self.assertEqual(disposable.history(), history)
                    self.assertEqual(actual['consumer_result'],
                                     disposable._replays[tail['request']['idempotency']]['result'])
                self.assertEqual(disposable._attempts, attempts_before)
                unchanged_envelope = copy.deepcopy(envelope)
                with patch.object(v.g.r.Model, 'dispatch', side_effect=AssertionError('live dispatched')) as dispatch_call, \
                     patch.object(v.g.r.d.Model, 'apply', side_effect=AssertionError('live applied')) as apply_call:
                    with self.assertRaises(v.ERRORS) as caught:
                        model.fenced_dispatch(identity, claim, consumer, envelope)
                self.assertEqual(caught.exception.code, 'protection-resolve-dispatch-lease')
                dispatch_call.assert_not_called(); apply_call.assert_not_called()
                self.assertEqual((consumer.snapshot(), consumer.history(), consumer._attempts),
                                 (native_before, history, attempts_before))
                self.assertEqual((model.snapshot(), f.construction(model)), (source_before, raw_before))
                self.assertEqual(envelope, unchanged_envelope)

    def test_protective_workspace_merge_denial_and_reconstruction(self):
        identity = 'ct112-protective-merge'
        model = self.case(); self.assertEqual(model.apply(f.event(model, identity=identity))['native']['path'], 'A')
        provenance, claim = self._ct108_claim(model, identity)
        source = model._source; workspace = v.g.j.w
        consumer = copy.deepcopy(source._workspace,
                                 {id(source._workspace.schemas): source._workspace.schemas})
        builder, envelope = self._ct112_workspace_merge(model, 'ct112-genuine-merge')
        q = envelope['request']; head = source._fork['result']['head']
        self.assertEqual((q['target_id'], q['expected']), (head['id'], head))
        self.assertEqual(q['actor'], source._fork['envelope']['request']['actor'])
        self.assertEqual(q['purpose'], source._fork['envelope']['request']['purpose'])
        self.assertEqual(len(q['identity_cut']), len(source._workspace._records))
        disposable = copy.deepcopy(consumer, {id(consumer.schemas): consumer.schemas})
        genuine = disposable.apply(copy.deepcopy(envelope))
        self.assertEqual((genuine['applied'], genuine['disposition']), (True, 'merged'))
        self.assertEqual((genuine['head']['id'], genuine['head']['revision']), (head['id'], '2'))
        self.assertEqual(disposable._heads[head['id']], genuine['head'])
        self.assertNotEqual(workspace.workspace_state(disposable), workspace.workspace_state(consumer))
        source_before = model.snapshot()
        consumer_before = copy.deepcopy(workspace.workspace_state(consumer))
        raw, envelope_before = f.construction(model), copy.deepcopy(envelope)
        native_apply = v.g.j.z.WorkspaceModel.apply; calls = []
        def actual_apply(owner, candidate):
            calls.append((owner, copy.deepcopy(candidate)))
            return native_apply(owner, candidate)
        with patch.object(v.g.j.z.WorkspaceModel, 'apply', actual_apply):
            receipt = model.fenced_workspace_merge(identity, claim, consumer, envelope)
        self.assertEqual(len(calls), 1)
        self.assertIsNot(calls[0][0], consumer)
        self.assertIsNot(calls[0][0], source._workspace)
        self.assertEqual(calls[0][1], envelope)
        self.assertEqual(calls[0][0]._heads[head['id']], genuine['head'])
        body = dict(version='ct112.owner-bound-workspace-denial.v1', inputs=v.contract_inputs(),
                    historical_provenance=True, protection_identity=identity, owner=claim,
                    activation=provenance['activation'], resource=provenance['resource'],
                    workspace=dict(protected_construction_only=True, head=head,
                                   **{key: q[key] for key in ('source', 'contribution', 'result_cut', 'policy',
                                                               'target_lineage', 'actor', 'purpose')},
                                   source_basis=dict(seed=v.p.journal_digest(source._bootstrap['workspace']),
                                                     fork=v.p.journal_digest(source._fork['envelope']))),
                    command_digest=v.p.journal_digest(q), envelope_digest=v.p.journal_digest(envelope),
                    native_validation=dict(counterfactual=True, disposition='merged',
                                           result_digest=v.p.journal_digest(genuine)),
                    status='write-denied', reason='parent-suspending', workspace_applied=False,
                    old_owner_fenced_proof=None,
                    unresolved=provenance['unresolved'] + ['workspace_write_lease_binding'], grants=v.NO_GRANTS)
        expected = dict(body, evidence_digest=v.p.journal_digest(body))
        self.assertEqual(receipt, expected)
        self.assertEqual(provenance['parent']['phase'], 'suspending')
        self.assertEqual(provenance['resource']['revocation']['payload']['state'], 'revoked')
        self.assertEqual(provenance['resource']['intent']['operations'], ['run.activate', 'run.continue-wait'])
        self.assertFalse(any(receipt['grants'].values()))
        self.assertEqual((model.snapshot(), workspace.workspace_state(consumer), f.construction(model), envelope),
                         (source_before, consumer_before, raw, envelope_before))
        receipt['workspace']['source_basis']['seed'] = 'foreign'
        receipt['resource']['intent']['operations'].append('workspace.merge')
        receipt['unresolved'].clear(); receipt['grants']['physical_owner_fenced'] = True
        self.assertEqual(model.fenced_workspace_merge(identity, claim, consumer, envelope), expected)
        restored = v.Model(**copy.deepcopy(raw))
        recovered = copy.deepcopy(restored._source._workspace,
                                  {id(restored._source._workspace.schemas): restored._source._workspace.schemas})
        restored_before = restored.snapshot()
        recovered_before = copy.deepcopy(workspace.workspace_state(recovered))
        self.assertEqual(restored.fenced_workspace_merge(identity, claim, recovered, envelope), expected)
        self.assertEqual((restored.snapshot(), workspace.workspace_state(recovered), f.construction(restored)),
                         (restored_before, recovered_before, raw))
        self.assertEqual((model.snapshot(), workspace.workspace_state(consumer), f.construction(model), envelope),
                         (source_before, consumer_before, raw, envelope_before))

    def test_workspace_merge_denial_rejects_unrelated_or_corrupt_inputs(self):
        identity = 'ct112-merge-failures'
        model = self.case(); self.assertEqual(model.apply(f.event(model, identity=identity))['native']['path'], 'A')
        _, claim = self._ct108_claim(model, identity)
        source = model._source; workspace = v.g.j.w; native = v.g.j.z.WorkspaceModel
        consumer = copy.deepcopy(source._workspace,
                                 {id(source._workspace.schemas): source._workspace.schemas})
        builder, good = self._ct112_workspace_merge(model, 'ct112-failures-merge')
        source_before, raw_before = model.snapshot(), f.construction(model)

        def rejected(envelope=good, *, owner=model, who=identity, binding=claim, target=consumer,
                     code=None, no_trial=False):
            previous = (copy.deepcopy(workspace.workspace_state(target)) if type(target) is native else None)
            raw_envelope = copy.deepcopy(envelope)
            if no_trial:
                with patch.object(native, 'apply', side_effect=AssertionError('unexpected trial')) as call:
                    with self.assertRaises(v.ERRORS) as caught:
                        owner.fenced_workspace_merge(who, binding, target, envelope)
                call.assert_not_called()
            else:
                with self.assertRaises(v.ERRORS) as caught:
                    owner.fenced_workspace_merge(who, binding, target, envelope)
            if code is not None: self.assertEqual(caught.exception.code, code)
            if previous is not None: self.assertEqual(workspace.workspace_state(target), previous)
            self.assertEqual(envelope, raw_envelope)

        rejected(who='ct112-no-A', code='unresolved-protection', no_trial=True)
        denied = self.case(); denial = f.event(denied, identity='ct112-B-only', handling='unresolved')
        self.assertEqual(denied.apply(denial)['native']['path'], 'B')
        denied_before = denied.snapshot()
        rejected(owner=denied, who='ct112-B-only', code='unresolved-protection', no_trial=True)
        self.assertEqual(denied.snapshot(), denied_before)
        for field in ('parent', 'ownership', 'fencing'):
            with self.subTest(owner=field):
                wrong = copy.deepcopy(claim)
                if field == 'ownership': wrong[field] = '999'
                else: wrong[field]['id'] = 'foreign'
                rejected(binding=wrong, code='protection-workspace-owner', no_trial=True)
        rejected(target={}, code='protection-workspace-owner-type', no_trial=True)
        wrong_schema = copy.deepcopy(consumer, {id(consumer.schemas): consumer.schemas})
        wrong_schema.schemas = object()
        rejected(target=wrong_schema, code='protection-workspace-owner-type', no_trial=True)

        for field in ('_heads', '_records', '_workspace_ids', '_bindings', '_replays'):
            with self.subTest(full_state=field):
                altered = copy.deepcopy(consumer, {id(consumer.schemas): consumer.schemas})
                if field == '_heads': altered._heads['fork']['id'] = 'foreign'
                elif field == '_records': altered._records.append(copy.deepcopy(altered._records[-1]))
                elif field == '_workspace_ids': altered._workspace_ids.add('foreign')
                elif field == '_bindings':
                    key = next(iter(altered._bindings)); altered._bindings[key] = 'sha256:' + '0' * 64
                else: altered._replays['foreign'] = copy.deepcopy(next(iter(altered._replays.values())))
                rejected(target=altered, code='protection-workspace-source', no_trial=True)

        for field in ('target', 'lineage', 'actor', 'purpose', 'source', 'read', 'fork', 'replayed-id'):
            with self.subTest(request=field):
                variant = copy.deepcopy(builder)
                q = variant.request
                if field == 'target': q['target_id'] = 'a'
                elif field == 'lineage': q['target_lineage']['tenant'] = 'foreign'
                elif field == 'actor': q['actor']['id'] = 'foreign'
                elif field == 'purpose': q['purpose'] = 'foreign'
                elif field == 'source': q['source'] = source._workspace._heads['b']
                elif field in ('read', 'fork'):
                    q['operation'] = field; q.pop('policy'); q.pop('outcome')
                    q['source'] = source._fork['result']['head']
                    q['contribution'] = q['result_cut'] = next(
                        row['payload']['cut'] for row in variant.records if row['ref'] == q['source'])
                    if field == 'read': q['expected'] = q['source']
                    else: q.update(target_id='ct112-new-fork', expected=None)
                else: q['idempotency'] = source._fork['envelope']['request']['idempotency']
                candidate = variant.envelope()
                expected = {'target': 'protection-workspace-target',
                            'lineage': 'binding-workspace-lineage',
                            'actor': 'binding-workspace-actor-purpose',
                            'purpose': 'binding-workspace-actor-purpose',
                            'source': 'contribution-binding',
                            'read': 'binding-workspace-lineage',
                            'fork': 'binding-workspace-lineage',
                            'replayed-id': 'binding-fresh-workspace-event'}[field]
                rejected(candidate, code=expected, no_trial=field != 'source')

        malformed = copy.deepcopy(good); malformed['request']['expected'] = 'foreign'
        rejected(malformed, code='schema', no_trial=True)
        stale = copy.deepcopy(builder); stale.request['expected'] = source._workspace._heads['a']
        rejected(stale.envelope(), code='protection-workspace-not-merged')
        stale_proof = copy.deepcopy(good)
        stale_proof['database']['current'].remove(stale_proof['proofs'][-1])
        rejected(stale_proof, code='stale-reference')
        refused = copy.deepcopy(good)
        old_ref = refused['proofs'][-1]
        index = next(i for i, row in enumerate(refused['database']['records']) if row['ref'] == old_ref)
        row = refused['database']['records'][index]
        new_row = v.g.j.z.record('predicate', old_ref['id'], dict(row['payload'], outcome='refuse'),
                                 old_ref['revision'])
        refused['database']['records'][index] = new_row
        refused['database']['current'] = f.original.joint.ws.replace(
            refused['database']['current'], old_ref, new_row['ref'])
        refused['proofs'][-1] = new_row['ref']
        rejected(refused, code='predicate-refuse')
        missing = copy.deepcopy(builder); missing.request['result_cut'] = source._fork['envelope']['request']['result_cut']
        rejected(missing.envelope(), code='merge-coverage')

        head = source._fork['result']['head']
        forged = dict(applied=True, disposition='merged', head=dict(head, revision='2'))
        with patch.object(native, 'apply', return_value=forged) as call:
            rejected(code='protection-workspace-not-merged')
        call.assert_called_once()
        with patch.object(native, 'apply', side_effect=RuntimeError('native fault')) as call:
            with self.assertRaisesRegex(RuntimeError, 'native fault'):
                model.fenced_workspace_merge(identity, claim, consumer, good)
        call.assert_called_once()
        native_apply = native.apply
        def commit_then_lose(owner, envelope):
            result = native_apply(owner, envelope)
            self.assertTrue(result['applied'])
            raise RuntimeError('lost counterfactual result')
        with patch.object(native, 'apply', autospec=True, side_effect=commit_then_lose) as call:
            with self.assertRaisesRegex(RuntimeError, 'lost counterfactual result'):
                model.fenced_workspace_merge(identity, claim, consumer, good)
        call.assert_called_once()
        self.assertEqual((model.snapshot(), f.construction(model)), (source_before, raw_before))
        self.assertEqual(workspace.workspace_state(consumer), workspace.workspace_state(source._workspace))
        self.assertEqual(good, builder.envelope())

    def test_workspace_lease_cut_binding_and_reconstruction(self):
        identity = 'ct113-supplied-lease'
        model = self.case()
        self.assertEqual(model.apply(f.event(model, identity=identity))['native']['path'], 'A')
        provenance, claim = self._ct108_claim(model, identity)
        source = model._source; workspace = v.g.j.w; native = v.g.j.z.WorkspaceModel
        consumer = copy.deepcopy(source._workspace,
                                 {id(source._workspace.schemas): source._workspace.schemas})
        _, envelope = self._ct112_workspace_merge(model, 'ct113-genuine-merge')
        disposable = copy.deepcopy(consumer, {id(consumer.schemas): consumer.schemas})
        native_merge = disposable.apply(copy.deepcopy(envelope))
        self.assertEqual((native_merge['applied'], native_merge['disposition']), (True, 'merged'))
        old_receipt = model.fenced_workspace_merge(identity, claim, consumer, envelope)
        self.assertEqual(old_receipt['version'], 'ct112.owner-bound-workspace-denial.v1')
        self.assertNotIn('workspace_lease', old_receipt)
        cut, use, builder = self._ct113_lease_cut(model, provenance, claim, envelope)
        actual = v.g.r.Model(copy.deepcopy(cut['config']), copy.deepcopy(cut['history']))
        native_positive = actual.check_use(copy.deepcopy(cut['proof']))
        self.assertTrue(native_positive['lease_use_conformant'])
        self.assertEqual(actual.proof(), cut['proof'])
        original_config = source._resource_bootstrap['config']
        self.assertEqual({key: cut['config'][key] for key in original_config
                          if key not in ('subject', 'payload_digest')},
                         {key: original_config[key] for key in original_config
                          if key not in ('subject', 'payload_digest')})
        self.assertEqual(set(cut['config']), set(original_config))
        self.assertEqual(cut['config']['subject'], v.e.ref('platform-technical-operation',
            'ct113:workspace-merge:' + v.p.journal_digest(use), '1', use))
        self.assertEqual(cut['config']['payload_digest'], v.e.digest(use))
        self.assertEqual(cut['config']['resource'], original_config['resource'])
        self.assertEqual(source._resource_bootstrap['intent']['operations'],
                         ['run.activate', 'run.continue-wait'])
        self.assertNotEqual(actual.config_digest, source._resource.config_digest)
        self.assertEqual(cut['proof']['holder'], provenance['resource']['activation_proof']['holder'])
        with self.assertRaises(v.g.r.Rejection) as caught:
            source._resource.check_use(source._resource.proof())
        self.assertEqual(caught.exception.code, 'lease-not-positive')
        parent_config = source._bootstrap['parent']['source']
        self.assertEqual(envelope['request']['actor'], v.g.j.w.actor_reference(parent_config['config']['actor']))
        self.assertEqual(envelope['request']['purpose'], parent_config['source_config']['purpose'])
        root = parent_config['config']['parent']
        self.assertEqual(envelope['request']['target_lineage'], dict(zip(
            ('business', 'client', 'tenant', 'principal'),
            source._parent.execution()['runs'][root]['lineage'])))
        source_before = model.snapshot(); raw_before = f.construction(model)
        consumer_before = copy.deepcopy(workspace.workspace_state(consumer))
        envelope_before, cut_before = copy.deepcopy(envelope), copy.deepcopy(cut)
        real_check, real_apply = v.g.r.Model.check_use, native.apply
        checks, trials = [], []
        def checked(owner, proof):
            checks.append(owner.config_digest)
            return real_check(owner, proof)
        def trial(owner, candidate):
            trials.append(owner)
            return real_apply(owner, candidate)
        with patch.object(v.g.r.Model, 'check_use', checked), patch.object(native, 'apply', trial):
            receipt = model.fenced_workspace_merge(identity, claim, consumer, envelope,
                                                   workspace_lease=cut)
        self.assertEqual(checks.count(actual.config_digest), 1)
        self.assertEqual(len(trials), 1)
        self.assertIsNot(trials[0], consumer)
        self.assertIsNot(trials[0], source._workspace)
        expected_lease = dict(version='ct113.supplied-workspace-lease-cut.v1', status='scope-compatible',
            currentness='supplied-journal-only', authoritative_workspace_assignment=False,
            physical_writer_assignment=None, intent=use, binding=actual._binding(),
            proof=cut['proof'], source_basis=v.g.source_basis(actual),
            native_check=dict(accepted=True, reason=None, result=native_positive))
        expected = {key: copy.deepcopy(value) for key, value in old_receipt.items()
                    if key != 'evidence_digest'}
        expected.update(version='ct113.workspace-lease-cut-denial.v1', workspace_lease=expected_lease)
        expected['evidence_digest'] = v.p.journal_digest(expected)
        self.assertEqual(receipt, expected)
        self.assertEqual(receipt['native_validation']['counterfactual'], True)
        self.assertEqual((receipt['status'], receipt['workspace_applied'], receipt['old_owner_fenced_proof']),
                         ('write-denied', False, None))
        self.assertIn('workspace_write_lease_binding', receipt['unresolved'])
        self.assertFalse(any(receipt['grants'].values()))
        self.assertEqual((model.snapshot(), workspace.workspace_state(consumer), f.construction(model),
                          envelope, cut),
                         (source_before, consumer_before, raw_before, envelope_before, cut_before))
        receipt['workspace_lease']['intent']['workspace']['head']['id'] = 'mutated'
        receipt['workspace_lease']['source_basis']['history'] = 'mutated'
        receipt['grants']['operation_authorized'] = True
        self.assertEqual(model.fenced_workspace_merge(identity, claim, consumer, envelope,
                                                       workspace_lease=cut), expected)
        self.assertEqual(model.fenced_workspace_merge(identity, claim, consumer, envelope), old_receipt)
        restored = v.Model(**copy.deepcopy(raw_before))
        recovered = copy.deepcopy(restored._source._workspace,
                                  {id(restored._source._workspace.schemas): restored._source._workspace.schemas})
        restored_before = restored.snapshot()
        tuple_cut = dict(config=copy.deepcopy(cut['config']),
                         history=tuple(copy.deepcopy(cut['history'])),
                         proof=copy.deepcopy(cut['proof']))
        tuple_before = copy.deepcopy(tuple_cut)
        self.assertEqual(restored._workspace_lease(tuple_cut, provenance, claim, envelope),
                         expected_lease)
        self.assertEqual(restored.fenced_workspace_merge(identity, claim, recovered, envelope,
                                                          workspace_lease=tuple_cut), expected)
        self.assertEqual((restored.snapshot(), f.construction(restored),
                          workspace.workspace_state(recovered), tuple_cut),
                         (restored_before, raw_before, consumer_before, tuple_before))

        builder.apply('revoke')
        stale_current = dict(config=copy.deepcopy(cut['config']), history=builder.m.history(),
                             proof=copy.deepcopy(cut['proof']))
        with self.assertRaises(v.g.r.Rejection) as caught:
            v.g.r.Model(stale_current['config'], stale_current['history']).check_use(
                stale_current['proof'])
        self.assertEqual(caught.exception.code, 'stale-lease-proof')
        with self.assertRaises(v.ERRORS) as caught:
            model._workspace_lease(stale_current, provenance, claim, envelope)
        self.assertEqual(caught.exception.code, 'stale-lease-proof')
        negative = dict(config=copy.deepcopy(cut['config']), history=builder.m.history(), proof=builder.m.proof())
        negative_before = copy.deepcopy(negative)
        current = v.g.r.Model(copy.deepcopy(negative['config']), copy.deepcopy(negative['history']))
        with self.assertRaises(v.g.r.Rejection) as caught:
            current.check_use(copy.deepcopy(negative['proof']))
        self.assertEqual(caught.exception.code, 'lease-not-positive')
        denied = model.fenced_workspace_merge(identity, claim, consumer, envelope, workspace_lease=negative)
        self.assertEqual(denied['workspace_lease']['native_check'],
                         dict(accepted=False, reason='lease-not-positive', result=None))
        self.assertEqual(denied['workspace_lease']['proof'], current.proof())
        self.assertEqual(denied['workspace_lease']['source_basis'], v.g.source_basis(current))
        self.assertEqual((denied['status'], denied['workspace_applied'],
                          denied['workspace_lease']['physical_writer_assignment']),
                         ('write-denied', False, None))
        self.assertEqual(denied['unresolved'], old_receipt['unresolved'])
        self.assertFalse(any(denied['grants'].values()))
        negative_body = {key: copy.deepcopy(value) for key, value in denied.items()
                         if key != 'evidence_digest'}
        self.assertEqual(denied['evidence_digest'], v.p.journal_digest(negative_body))
        self.assertEqual(restored.fenced_workspace_merge(identity, claim, recovered, envelope,
                                                          workspace_lease=copy.deepcopy(negative)), denied)
        self.assertEqual((restored.snapshot(), f.construction(restored),
                          workspace.workspace_state(recovered)),
                         (restored_before, raw_before, consumer_before))
        self.assertEqual((model.snapshot(), workspace.workspace_state(consumer), f.construction(model),
                          envelope, cut, negative),
                         (source_before, consumer_before, raw_before, envelope_before, cut_before,
                          negative_before))

    def test_workspace_lease_cut_rejects_mismatched_sources(self):
        identity = 'ct113-lease-failures'
        model = self.case()
        self.assertEqual(model.apply(f.event(model, identity=identity))['native']['path'], 'A')
        provenance, claim = self._ct108_claim(model, identity)
        source = model._source; native = v.g.j.z.WorkspaceModel; workspace = v.g.j.w
        consumer = copy.deepcopy(source._workspace,
                                 {id(source._workspace.schemas): source._workspace.schemas})
        _, envelope = self._ct112_workspace_merge(model, 'ct113-failures-merge')
        cut, _, _ = self._ct113_lease_cut(model, provenance, claim, envelope)
        source_before, raw_before = model.snapshot(), f.construction(model)
        consumer_before = copy.deepcopy(workspace.workspace_state(consumer))
        envelope_before, cut_before = copy.deepcopy(envelope), copy.deepcopy(cut)

        def rejected(value, expected, candidate=envelope):
            raw = copy.deepcopy(value)
            with self.assertRaises(v.ERRORS) as caught:
                model._workspace_lease(value, provenance, claim, candidate)
            self.assertEqual(caught.exception.code, expected)
            self.assertEqual(value, raw)

        original = source._resource_bootstrap
        rejected(dict(config=original['config'], history=original['history'],
                      proof=source._anchor['payload']['proof']), 'protection-workspace-lease-binding')
        for field in ('subject', 'payload_digest', 'resource', 'capability', 'profile',
                      'provider', 'configuration', 'policy', 'purpose', 'holders',
                      'scope', 'actor', 'lineage'):
            with self.subTest(native_valid_config=field):
                config = copy.deepcopy(cut['config'])
                if field == 'payload_digest': config[field] = v.e.digest(['foreign-payload'])
                elif field == 'purpose': config[field] = 'foreign-workspace-purpose'
                elif field == 'holders':
                    active = provenance['resource']['activation_proof']['holder']
                    old = next(ref for ref in config['holders'] if ref != active)
                    config[field] = sorted([f.original.resource.ext('worker', 'ct113-other') if ref == old else ref
                                            for ref in config['holders']], key=v.g.r.common.canonical_json)
                elif field == 'scope':
                    kind = 'tenant' if config['scope']['kind'] == 'principal' else 'principal'
                    fields = ('business_application', 'client_application', 'tenant')
                    if kind == 'principal': fields += ('principal',)
                    config['scope'] = dict(kind=kind, **{key: copy.deepcopy(config['actor'][key])
                                                        for key in fields})
                elif field == 'actor':
                    ct02 = f.original.resource.d.t.a
                    suffix = 'two' if config['actor'] != ct02.actor('two') else 'one'
                    config['actor'] = ct02.actor(suffix)
                    config['scope'] = ct02.boundary(suffix)
                elif field == 'lineage':
                    # CT02's existing tenant chain admits one more authenticated sibling.
                    sibling = ['ct02.fixture.principal',
                               config['lineage']['namespace_owners']['principal'][0], 'ct113-sibling']
                    config['lineage']['nodes'].append(dict(kind='principal', identity=sibling,
                                                            parent=copy.deepcopy(config['actor']['tenant'])))
                    config['lineage']['authenticated_actors'].append(
                        dict(kind='tenant_principal', identity=sibling))
                else:
                    config[field] = f.original.resource.ext(config[field]['kind'], 'ct113-other-' + field)
                other = f.original.resource.Builder(config).activated().m
                value = dict(config=config, history=other.history(), proof=other.proof())
                self.assertTrue(v.g.r.Model(config, value['history']).check_use(value['proof'])
                                ['lease_use_conformant'])
                rejected(value, 'protection-workspace-lease-binding')

        for value in (dict(config=cut['config'], history=cut['history']),
                      dict(config=cut['config'], proof=cut['proof']),
                      dict(history=cut['history'], proof=cut['proof']),
                      dict(cut, extra='not-admitted')):
            rejected(value, 'protection-workspace-lease-input')
        no_proof_shape = copy.deepcopy(cut); no_proof_shape['proof'] = []
        rejected(no_proof_shape, 'schema')
        bad_proof_shape = copy.deepcopy(cut); bad_proof_shape['proof'] = {}
        rejected(bad_proof_shape, 'schema')
        # owned=True admits tuple/set structure to the wrapper's bounded pass;
        # the exact config binding and CT33's JSON schema still reject these.
        non_json_config = copy.deepcopy(cut); non_json_config['config']['purpose'] = {'foreign'}
        with self.assertRaises(v.g.r.Rejection) as native_error:
            v.g.r.Model(non_json_config['config'])
        self.assertEqual(native_error.exception.code, 'json-type')
        rejected(non_json_config, 'protection-workspace-lease-binding')
        non_json_proof = copy.deepcopy(cut); non_json_proof['proof']['token'] = {'foreign'}
        with self.assertRaises(v.g.r.Rejection) as native_error:
            v.g.r.Model(cut['config'], cut['history']).check_use(non_json_proof['proof'])
        self.assertEqual(native_error.exception.code, 'json-type')
        rejected(non_json_proof, 'json-type')
        non_json_event = copy.deepcopy(cut)
        non_json_event['history'][0]['request']['reason'] = {'foreign'}
        with self.assertRaises(v.g.r.Rejection) as native_error:
            v.g.r.Model(non_json_event['config'], non_json_event['history'])
        self.assertEqual(native_error.exception.code, 'json-type')
        rejected(non_json_event, 'json-type')

        # These invalid raw inputs probe only the outer expanded-byte budget;
        # neither is a native-valid large CT33 journal.
        shared = 'x' * v.p.MAX_STRING
        above_default = dict(cut, extra=[shared] * 9)
        expanded = dict(cut, extra=[shared] * 129)
        actual_bound, bounded_args, admitted_sizes = v.p.bounded, [], []
        def checked_bound(value, limit=v.p.MAX_EVENT_BYTES, owned=False):
            if value is above_default or value is expanded:
                bounded_args.append((limit, owned))
            size = actual_bound(value, limit, owned=owned)
            if value is above_default: admitted_sizes.append(size)
            return size
        with patch.object(v.p, 'bounded', side_effect=checked_bound), \
             patch.object(v.g.r, 'Model', side_effect=AssertionError('CT33 copied before bound')) as constructor:
            with self.assertRaises(v.ERRORS) as shape_error:
                model._workspace_lease(above_default, provenance, claim, envelope)
            with self.assertRaises(v.p.Rejection) as bounded_error:
                model._workspace_lease(expanded, provenance, claim, envelope)
        self.assertEqual(shape_error.exception.code, 'protection-workspace-lease-input')
        self.assertEqual(bounded_error.exception.code, 'composite-byte-limit')
        self.assertEqual(bounded_args, [(v.MAX_STATE, True)] * 2)
        self.assertEqual(len(admitted_sizes), 1)
        self.assertGreater(admitted_sizes[0], v.p.MAX_EVENT_BYTES)
        self.assertLess(admitted_sizes[0], v.MAX_STATE)
        constructor.assert_not_called()

        wrong_holder = next(ref for ref in cut['config']['holders']
                            if ref != provenance['resource']['activation_proof']['holder'])
        holder_builder = f.original.resource.Builder(copy.deepcopy(cut['config']))
        holder_builder.apply('plan', holder=wrong_holder)
        holder_builder.apply('activate', holder=wrong_holder)
        holder_cut = dict(config=copy.deepcopy(cut['config']), history=holder_builder.m.history(),
                          proof=holder_builder.m.proof())
        self.assertTrue(v.g.r.Model(holder_cut['config'], holder_cut['history'])
                        .check_use(holder_cut['proof'])['lease_use_conformant'])
        rejected(holder_cut, 'protection-workspace-lease-holder')
        _, other_envelope = self._ct112_workspace_merge(model, 'ct113-other-valid-merge')
        disposable = copy.deepcopy(consumer, {id(consumer.schemas): consumer.schemas})
        self.assertTrue(disposable.apply(copy.deepcopy(other_envelope))['applied'])
        rejected(cut, 'protection-workspace-lease-binding', other_envelope)

        stale = copy.deepcopy(cut); stale['proof']['token'] = 'sha256:' + '0' * 64
        with self.assertRaises(v.g.r.Rejection) as native_error:
            v.g.r.Model(stale['config'], stale['history']).check_use(stale['proof'])
        self.assertEqual(native_error.exception.code, 'stale-lease-proof')
        rejected(stale, 'stale-lease-proof')
        malformed = copy.deepcopy(cut); malformed['proof']['holder'] = 'foreign'
        with self.assertRaises(v.g.r.Rejection) as native_error:
            v.g.r.Model(malformed['config'], malformed['history']).check_use(malformed['proof'])
        self.assertEqual(native_error.exception.code, 'schema')
        rejected(malformed, 'schema')
        unrepresentable = copy.deepcopy(cut['config'])
        unrepresentable['subject'] = source._fork['result']['head']
        with self.assertRaises(v.g.r.Rejection) as native_error:
            v.g.r.Model(unrepresentable)
        self.assertEqual(native_error.exception.code, 'subject-kind')
        duplicate = copy.deepcopy(cut); duplicate['history'].append(copy.deepcopy(duplicate['history'][-1]))
        with self.assertRaises(v.g.r.Rejection):
            v.g.r.Model(duplicate['config'], duplicate['history'])
        with self.assertRaises(v.ERRORS):
            model._workspace_lease(duplicate, provenance, claim, envelope)
        corrupt = copy.deepcopy(cut); corrupt['history'][0]['payload_digest'] = 'sha256:' + '0' * 64
        with self.assertRaises(v.g.r.Rejection):
            v.g.r.Model(corrupt['config'], corrupt['history'])
        with self.assertRaises(v.ERRORS):
            model._workspace_lease(corrupt, provenance, claim, envelope)
        short = copy.deepcopy(cut); short['history'] = short['history'][:1]
        rejected(short, 'protection-workspace-lease-prefix')

        # CT33's native late-effect sequence leaves a current positive Lease,
        # but its unresolved effect cut independently defeats check_use.
        effects = f.original.resource.Builder(copy.deepcopy(cut['config']))
        effects.apply('plan', holder=cut['proof']['holder'])
        effects.apply('activate', holder=cut['proof']['holder'])
        effects.apply('revoke')
        effects.apply('cleanup')
        effects.apply('observe-effect', evidence=effects.effect('succeeded'))
        effects.apply('reconcile', evidence=effects.resolution('succeeded'), outcome='succeeded')
        effects.apply('recover')
        self.assertTrue(effects.m.check_use(effects.m.proof())['lease_use_conformant'])
        effects.apply('observe-effect', evidence=effects.effect('failed'))
        unresolved = dict(config=copy.deepcopy(cut['config']), history=effects.m.history(),
                          proof=effects.m.proof())
        self.assertIsNotNone(unresolved['proof']['lease'])
        with self.assertRaises(v.g.r.Rejection) as native_error:
            v.g.r.Model(unresolved['config'], unresolved['history']).check_use(unresolved['proof'])
        self.assertEqual(native_error.exception.code, 'effect-unresolved')
        rejected(unresolved, 'effect-unresolved')

        with patch.object(native, 'apply', side_effect=AssertionError('unexpected Workspace trial')) as trial:
            with self.assertRaises(v.ERRORS) as caught:
                model.fenced_workspace_merge(identity, claim, consumer, envelope, workspace_lease=stale)
        self.assertEqual(caught.exception.code, 'stale-lease-proof')
        trial.assert_not_called()

        actual_check = v.g.r.Model.check_use
        def wrong_result(owner, proof):
            observed = actual_check(owner, proof)
            observed['decision']['id'] = 'foreign'
            return observed
        with patch.object(v.g.r.Model, 'check_use', autospec=True, side_effect=wrong_result):
            rejected(cut, 'protection-workspace-lease-result')
        with patch.object(v.g.r.Model, 'check_use', autospec=True,
                          side_effect=RuntimeError('native check lost')):
            with self.assertRaisesRegex(RuntimeError, 'native check lost'):
                model._workspace_lease(cut, provenance, claim, envelope)
        self.assertEqual((model.snapshot(), f.construction(model), workspace.workspace_state(consumer),
                          envelope, cut),
                         (source_before, raw_before, consumer_before, envelope_before, cut_before))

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
