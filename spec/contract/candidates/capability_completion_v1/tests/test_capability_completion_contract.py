"""Finite CT43 owner contract tests with pinned CT12 and CT11 proofs."""
import copy
import sys
import unittest

import validate_capability_completion as v

sys.modules['validate_transformation'] = v.t
sys.modules['validate_artifact'] = v.a
sys.modules['validate_provider'] = v.t.provider
ct12 = v.launcher.load_checked('_ct43_transformation_fixtures',
    v.ROOT.parent / 'transformation_v1/tests/test_transformation_contract.py',
    '690dd45cc9514efeedd8136a0546b45f8db7fe3fe32b572733d4939c24b0fcf8')
c = v.c


def ext(kind, name):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


class Builder:
    ROLES = ('authorization', 'sources', 'invocation', 'accounting',
             'semantics', 'effects', 'cancellation', 'transformation')

    def __init__(self, transformation=False):
        self.upstream = ct12.Builder() if transformation else None
        self.cap = self.upstream.p.cap if transformation else ct12.p.base.fixture()
        self.lineage = copy.deepcopy(ct12.a.lineage())
        self.config = dict(lineage=copy.deepcopy(self.lineage), scope=ct12.a.boundary(),
            actor=ct12.a.actor(), capability=self.cap.database(), purpose='use exact capability',
            policy=ext('capability-completion-governance', 'policy-one'),
            clock=ext('clock', 'clock-one'), epoch='epoch-one', owner_id='operation-one',
            inputs=v.contract_inputs())
        self.model = v.Model(self.config)
        self.seq = 0
        self.operation = None
        self.completion = None
        self.artifact_builder = None
        self.artifact_model = None
        self.body = self.transformation_body() if transformation else self.generic_body()
        self.observations = []
        self.dispatch = []

    def generic_body(self):
        sources = []
        return dict(issuer=v.OWNER, scope=copy.deepcopy(self.config['scope']),
            surface=copy.deepcopy(self.cap.request['surface']), semantics='no-output semantic work',
            sources=sources, source_cut=v.source_cut(sources), targets=[], no_output=True,
            completion=ext('completion-semantics', 'semantics-one'), omissions=[],
            lossiness='lossless', loss_reason=None,
            invocation=ext('capability-invocation', 'invocation-one'),
            authorization=ext('operation-authorization', 'authorization-one'),
            accounting=ext('accounting-operation', 'accounting-one'),
            mode='generic', transformation=None)

    def transformation_body(self):
        intent = self.upstream.intent
        return dict(issuer=v.OWNER, scope=copy.deepcopy(self.config['scope']),
            surface=copy.deepcopy(intent['surface']), semantics=intent['semantics'],
            sources=copy.deepcopy(intent['sources']), source_cut=v.source_cut(intent['sources']),
            targets=[dict(target, eligibility_required=False) for target in intent['targets']],
            no_output=False, completion=ext('completion-semantics', 'transformation-semantics'),
            omissions=copy.deepcopy(intent['omissions']), lossiness=intent['lossiness'],
            loss_reason=intent['loss_reason'],
            invocation=ext('capability-invocation', 'transformation-invocation'),
            authorization=ext('operation-authorization', 'transformation-authorization'),
            accounting=ext('accounting-operation', 'transformation-accounting'),
            mode='transformation', transformation=self.upstream.revision)

    def prepare_transformation(self):
        upstream, model = self.upstream, ct12.v.Model(schemas=ct12.SCHEMAS)
        upstream.create(model)
        self.body = self.transformation_body()
        return model

    def prepare_generic_output(self, required=True, eligibility_required=False):
        self.artifact_builder = ct12.a.Builder()
        self.artifact_model = v.a.Model(schemas=v.UPSTREAM.artifact)
        source = self.artifact_model.apply(self.artifact_builder.envelope(target='input'))['subject']
        self.body.update(sources=[source], source_cut=v.source_cut([source]),
            targets=[dict(name='output', previous=None, required=required,
                          media='text/plain', eligibility_required=eligibility_required)],
            no_output=False)
        return source

    def materialize_generic_output(self, partial=False):
        b, m = self.artifact_builder, self.artifact_model
        ref = b.add_source(b'derived report', name='generic-output')
        index = next(i for i, row in enumerate(b.records) if row['ref'] == ref)
        payload = copy.deepcopy(b.records[index]['payload'])
        payload['lineage'] = copy.deepcopy(b.records[0]['payload']['lineage'])
        payload['producer'] = v.producer_reference(self.operation)
        new = c.record('source', ref['id'], payload)
        b.records[index] = new
        b.current = [new['ref'] if x == ref else x for x in b.current]
        b.source = new['ref']
        promoted = m.apply(b.envelope(target='output', expected=None))
        return dict(target='output', subject=promoted['subject'], partial=partial,
            source_order=copy.deepcopy(self.body['sources']), omissions=[], lossiness='lossless')

    def eligibility_check(self, output, outcome='eligible'):
        b, model = self.artifact_builder, self.artifact_model
        issued = model.apply(b.envelope('eligibility', subject=output['subject'],
            expected=None, outcome=outcome, purpose=self.config['purpose']))
        return b.envelope('delivery.check', subject=output['subject'],
            eligibility=issued['eligibility'], purpose=self.config['purpose'])

    def complete_transformation(self, model):
        self.upstream.output()
        self.upstream.observe()
        self.upstream.complete(model)

    def artifacts(self):
        b, model = ((self.upstream.a, self.upstream.am) if self.upstream else
                    (self.artifact_builder, self.artifact_model))
        return dict(history=model.history(), content=dict(records=copy.deepcopy(b.records),
            current=copy.deepcopy(b.current), lineage=copy.deepcopy(b.lineage)), checks=[])

    def transformation_proof(self, model, consume=True):
        b = self.upstream
        return dict(history=model.history(), revision=b.revision, decision=b.decision,
                    consume=b.envelope('consume') if consume else None)

    def semantic(self, conclusion='satisfied', outputs=None, name='observation-one'):
        outputs = [] if outputs is None else outputs
        return c.record('capability-semantic-observation', name,
            dict(issuer=v.OWNER, operation=self.operation, semantics=self.body['semantics'],
                 source_cut=self.body['source_cut'], output_cut=c.digest(outputs),
                 completion=self.body['completion'], conclusion=conclusion,
                 evidence=ext('semantic-evidence', name), reason='owner verified conclusion'))

    def physical(self, effects='converged', disposition='dispatched', outcome='succeeded',
                 reconciliation=None):
        previous = self.dispatch[-1]['ref'] if self.dispatch else None
        n = str(len(self.dispatch) + 1)
        row = c.record('capability-normalized-outcome', c.digest(['ct43.dispatch', self.body['invocation']]),
            dict(issuer='BP04-Dispatch', operation=self.operation, invocation=self.body['invocation'],
                 scope=self.config['scope'], previous=previous, disposition=disposition,
                 outcome=outcome, effects=effects, reconciliation=reconciliation,
                 observed_at=0, expires_at=1000), n)
        self.dispatch.append(row)
        return row

    def envelope(self, action='revise', data=None, artifacts=None, transformation=None,
                 outcomes=None, now=None):
        self.seq += 1
        if data is None:
            if action == 'revise':
                previous = self.model._revision
                revision = str(int(previous['revision']) + 1) if previous else '1'
                row = c.record('capability-operation-revision', self.config['owner_id'],
                               self.body, revision)
                data = dict(operation=row, previous=previous)
            else:
                data = dict(operation=self.operation, previous=self.model._completion,
                    outputs=[], observations=copy.deepcopy(self.observations),
                    dispatch=copy.deepcopy(self.dispatch), cancellation=None)
                if action == 'consume': data['completion'] = self.completion
        proof = dict(request=None, guards=[], artifacts=artifacts, transformation=transformation)
        roles = self.ROLES[:4] if action == 'revise' else self.ROLES
        sources = []
        for role in roles:
            old = self.model._sources.get(role)
            revision = str(int(old['revision']) + 1) if old else '1'
            source = c.record('completion-' + role + '-input',
                c.digest(['ct43.source', self.model.config_digest, role]),
                {'issuer': v.authority(role)['id'], 'role': role, 'sequence': self.seq}, revision)['ref']
            sources.append(dict(role=role, source=source))
        q = dict(issuer=v.OWNER, actor=self.config['actor'], scope=self.config['scope'],
                 purpose=self.config['purpose'], policy=self.config['policy'],
                 clock=self.config['clock'], epoch=self.config['epoch'], action=action,
                 data=data, idempotency='ct43-command-' + str(self.seq), expected=self.model._head,
                 now=max(self.model._now + 1, 1) if now is None else now,
                 inputs=v.ordered(sources), proof_cut='')
        proof['request'] = q
        q['proof_cut'] = v.proof_cut(proof)
        for item in sources:
            role, source = item['role'], item['source']
            previous = self.model._guard_heads.get(role)
            revision = str(int(previous['revision']) + 1) if previous else '1'
            payload = dict(role=role, issuer=v.authority(role)['id'], authority=v.authority(role),
                command_digest=v.command_digest(self.model.config_digest, q),
                config_digest=self.model.config_digest, purpose=q['purpose'], previous=previous,
                observed_at=0, expires_at=1000, outcome=(outcomes or {}).get(role, 'permit'), source=source)
            proof['guards'].append(c.record('capability-completion-input',
                c.digest(['ct43.input', self.model.config_digest, role]), payload, revision))
        return proof

    def revise(self, **kw):
        result = self.model.apply(self.envelope(**kw))
        self.operation = self.model.status()['operation']
        return result

    def decide(self, **kw):
        result = self.model.apply(self.envelope('decide', **kw))
        self.completion = self.model.status()['completion']
        return result


class CompletionTests(unittest.TestCase):
    def reject(self, b, envelope, code=None):
        before, history, supplied = b.model.snapshot(), b.model.history(), copy.deepcopy(envelope)
        with self.assertRaises(v.Rejection) as caught:
            b.model.apply(envelope)
        if code is not None: self.assertEqual(caught.exception.code, code)
        self.assertEqual(b.model.snapshot(), before)
        self.assertEqual(b.model.history(), history)
        self.assertEqual(envelope, supplied)

    def completed(self):
        b = Builder()
        b.revise()
        b.observations.append(b.semantic())
        b.physical()
        b.decide()
        return b

    def test_generic_no_output_positive(self):
        b = Builder()
        b.revise()
        self.assertIsNotNone(b.operation)
        b.observations.append(b.semantic())
        b.physical()
        result = b.decide()
        self.assertEqual(b.model.resolve(result['decision'])['outcome'], 'completed')
        consumed = b.model.apply(b.envelope('consume'))
        self.assertEqual(b.model.resolve(consumed['decision'])['outcome'], 'conformant')
        self.assertFalse(any(consumed[k] for k in v.NO_GRANTS))

    def test_failed_is_conclusive_with_unknown_effects(self):
        b = Builder()
        b.revise()
        b.observations.append(b.semantic('failed'))
        b.physical('unknown', 'possibly_dispatched', 'unknown')
        decision = b.decide()
        self.assertEqual(b.model.resolve(decision['decision'])['outcome'], 'failed')
        consumed = b.model.apply(b.envelope('consume'))
        self.assertEqual(b.model.resolve(consumed['decision'])['outcome'], 'unresolved')

    def test_cancelled_needs_authorization_and_converged_effects(self):
        b = Builder()
        b.revise()
        b.observations.append(b.semantic('cancelled'))
        b.physical()
        without = b.decide()
        self.assertEqual(b.model.resolve(without['decision'])['outcome'], 'unresolved')
        cancellation = c.record('capability-cancellation-authorization', 'cancel-one',
            dict(issuer='BP03-Authorization', operation=b.operation,
                invocation=b.body['invocation'], scope=b.config['scope'], outcome='authorized',
                observed_at=0, expires_at=1000))
        d = dict(operation=b.operation, previous=b.completion, outputs=[],
                 observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
                 cancellation=cancellation)
        authorized = b.decide(data=d)
        self.assertEqual(b.model.resolve(authorized['decision'])['outcome'], 'cancelled')

    def test_unknown_observation_then_exact_successor(self):
        b = Builder()
        b.revise()
        b.observations.append(b.semantic('unknown'))
        b.physical()
        first = b.decide()
        self.assertEqual(b.model.resolve(first['decision'])['outcome'], 'unresolved')
        b.observations.append(b.semantic('satisfied', name='observation-two'))
        second = b.decide()
        self.assertEqual(b.model.resolve(second['decision'])['outcome'], 'completed')

    def test_conflicting_final_observations_remain_unresolved(self):
        b = self.completed()
        b.observations.append(b.semantic('failed', name='contradiction'))
        conflict = b.decide()
        self.assertEqual(b.model.resolve(conflict['decision'])['outcome'], 'unresolved')
        old = b.envelope('decide', data=dict(operation=b.operation, previous=b.completion,
            outputs=[], observations=[b.observations[0]], dispatch=copy.deepcopy(b.dispatch),
            cancellation=None))
        self.reject(b, old, 'semantic-history-rollback')

    def test_possible_dispatch_cannot_be_promoted_by_later_succeeded_row(self):
        b = Builder()
        b.revise()
        b.observations.append(b.semantic())
        b.physical('unknown', 'possibly_dispatched', 'unknown')
        first = b.decide()
        self.assertEqual(b.model.resolve(first['decision'])['outcome'], 'unresolved')
        b.physical()
        second = b.decide()
        self.assertEqual(b.model.resolve(second['decision'])['outcome'], 'unresolved')

    def test_non_authoritative_timeout_or_callback_cannot_complete(self):
        b = Builder()
        b.revise()
        b.physical()
        result = b.decide()
        self.assertEqual(b.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertIsNone(b.model.resolve(result['decision'])['transformation_completion'])

    def test_exact_replay_and_payload_conflict(self):
        b = Builder()
        e = b.envelope()
        first = b.model.apply(e)
        self.assertEqual(b.model.apply(copy.deepcopy(e)), first)
        self.assertEqual(len(b.model.history()), 1)
        changed = copy.deepcopy(e)
        changed['request']['now'] += 1
        self.reject(b, changed, 'idempotency-payload-conflict')

    def test_stale_expected_head_and_type_confusion(self):
        b = Builder()
        e = b.envelope()
        b.model.apply(e)
        stale = b.envelope()
        stale['request']['expected'] = None
        self.reject(b, stale, 'expected-current')
        malformed = b.envelope()
        malformed['request']['now'] = True
        self.reject(b, malformed, 'schema')

    def test_required_artifact_output_and_source_order(self):
        b = Builder()
        b.prepare_generic_output()
        b.revise(artifacts=b.artifacts())
        output = b.materialize_generic_output()
        b.observations.append(b.semantic(outputs=[output]))
        b.physical()
        data = dict(operation=b.operation, previous=None, outputs=[output],
            observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
            cancellation=None)
        result = b.decide(data=data, artifacts=b.artifacts())
        decision = b.model.resolve(result['decision'])
        self.assertEqual(decision['outcome'], 'completed')
        self.assertEqual(decision['source_cut'], b.body['source_cut'])
        self.assertEqual(decision['outputs'], [output])

    def test_missing_required_output_is_not_completed(self):
        b = Builder()
        b.prepare_generic_output()
        b.revise(artifacts=b.artifacts())
        b.observations.append(b.semantic())
        b.physical()
        result = b.decide(artifacts=b.artifacts())
        self.assertEqual(b.model.resolve(result['decision'])['outcome'], 'unresolved')

    def test_optional_output_may_be_absent(self):
        b = Builder()
        b.prepare_generic_output(required=False)
        b.revise(artifacts=b.artifacts())
        b.observations.append(b.semantic())
        b.physical()
        result = b.decide(artifacts=b.artifacts())
        self.assertEqual(b.model.resolve(result['decision'])['outcome'], 'completed')

    def test_partial_output_cannot_be_relabelled_final(self):
        b = Builder()
        b.prepare_generic_output()
        b.revise(artifacts=b.artifacts())
        partial = b.materialize_generic_output(partial=True)
        b.observations.append(b.semantic(outputs=[partial]))
        b.physical()
        data = dict(operation=b.operation, previous=None, outputs=[partial],
            observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
            cancellation=None)
        first = b.decide(data=data, artifacts=b.artifacts())
        self.assertEqual(b.model.resolve(first['decision'])['outcome'], 'unresolved')
        changed = copy.deepcopy(partial)
        changed['partial'] = False
        data.update(previous=b.completion, outputs=[changed])
        self.reject(b, b.envelope('decide', data=data, artifacts=b.artifacts()),
                    'partial-output-rebind')

    def test_eligibility_required_is_independently_checked(self):
        b = Builder()
        b.prepare_generic_output(eligibility_required=True)
        b.revise(artifacts=b.artifacts())
        output = b.materialize_generic_output()
        b.observations.append(b.semantic(outputs=[output]))
        b.physical()
        data = dict(operation=b.operation, previous=None, outputs=[output],
            observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
            cancellation=None)
        first = b.decide(data=data, artifacts=b.artifacts())
        self.assertEqual(b.model.resolve(first['decision'])['outcome'], 'unresolved')
        check = b.eligibility_check(output)
        proof = b.artifacts()
        proof['checks'] = [check]
        data['previous'] = b.completion
        second = b.decide(data=data, artifacts=proof)
        self.assertEqual(b.model.resolve(second['decision'])['outcome'], 'completed')

    def test_invalid_source_order_is_rejected_atomically(self):
        b = Builder()
        b.prepare_generic_output()
        b.revise(artifacts=b.artifacts())
        output = b.materialize_generic_output()
        output['source_order'] = []
        b.observations.append(b.semantic(outputs=[output]))
        b.physical()
        data = dict(operation=b.operation, previous=None, outputs=[output],
            observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
            cancellation=None)
        self.reject(b, b.envelope('decide', data=data, artifacts=b.artifacts()),
                    'output-obligations')

    def test_config_lineage_parent_conflict_is_rejected(self):
        b = Builder()
        config = copy.deepcopy(b.config)
        tenant_two = next(x for x in config['lineage']['nodes']
                          if x['kind'] == 'tenant' and x['identity'][-1] == 'tenant-two')
        tenant_two['parent'] = ['ct02.fixture.client_application', 'fixture.owner',
                                'client_application-one']
        with self.assertRaises(v.Rejection) as caught:
            v.Model(config)
        self.assertEqual(caught.exception.code, 'capability-lineage')

    def test_mode_cannot_shift_from_generic_to_transformation(self):
        b = Builder()
        b.revise()
        b.body['mode'] = 'transformation'
        b.body['transformation'] = ext('transformation-revision', 'other-writer')
        self.reject(b, b.envelope(), 'semantic-operation-drift')

    def test_missing_and_refused_protected_guards_cannot_complete(self):
        for mode in ('missing', 'refuse', 'unknown'):
            with self.subTest(mode=mode):
                b = Builder()
                b.revise()
                b.observations.append(b.semantic())
                b.physical()
                e = b.envelope('decide', outcomes={'authorization': mode}
                               if mode != 'missing' else None)
                if mode == 'missing':
                    e['guards'] = [x for x in e['guards']
                                   if x['payload']['role'] != 'authorization']
                    e['request']['inputs'] = v.ordered([dict(role=x['payload']['role'],
                        source=x['payload']['source']) for x in e['guards']])
                    for i, row in enumerate(e['guards']):
                        payload = copy.deepcopy(row['payload'])
                        payload['command_digest'] = v.command_digest(b.model.config_digest, e['request'])
                        e['guards'][i] = c.record('capability-completion-input', row['ref']['id'],
                                                  payload, row['ref']['revision'])
                decision = b.model.apply(e)
                self.assertEqual(b.model.resolve(decision['decision'])['outcome'], 'unresolved')

    def test_guard_predecessor_and_protected_subject_rebinding(self):
        b = Builder()
        b.revise()
        b.observations.append(b.semantic())
        b.physical()
        bad = b.envelope('decide')
        row = bad['guards'][0]
        payload = copy.deepcopy(row['payload'])
        payload['previous'] = None
        bad['guards'][0] = c.record('capability-completion-input', row['ref']['id'],
                                   payload, row['ref']['revision'])
        self.reject(b, bad, 'guard-current-chain')
        second = b.envelope('decide')
        row = second['guards'][0]
        payload = copy.deepcopy(row['payload'])
        payload['source'] = b.model._sources['authorization']
        second['request']['inputs'] = v.ordered([dict(role=x['payload']['role'],
            source=payload['source'] if x['payload']['role'] == 'authorization'
            else x['payload']['source']) for x in second['guards']])
        for i, old in enumerate(second['guards']):
            p = copy.deepcopy(old['payload'])
            if p['role'] == 'authorization': p['source'] = payload['source']
            p['command_digest'] = v.command_digest(b.model.config_digest, second['request'])
            second['guards'][i] = c.record('capability-completion-input', old['ref']['id'],
                                           p, old['ref']['revision'])
        self.reject(b, second, 'source-subject-rebind')

    def test_wrong_request_input_cut_and_strict_lf(self):
        b = Builder()
        b.revise()
        e = b.envelope('decide')
        e['request']['inputs'] = []
        self.reject(b, e, 'request-input-cut')
        malformed = b.envelope('decide')
        malformed['request']['proof_cut'] += '\n'
        self.reject(b, malformed, 'schema')

    def test_precommit_and_postcommit_crash_replay(self):
        b = Builder()
        e = b.envelope()
        before = b.model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as pre:
            b.model.apply(e, fail_at='before_commit')
        self.assertFalse(pre.exception.committed)
        self.assertEqual(b.model.snapshot(), before)
        with self.assertRaises(v.SimulatedCrash) as post:
            b.model.apply(e, fail_at='after_commit')
        self.assertTrue(post.exception.committed)
        self.assertEqual(len(b.model.history()), 1)
        recovered = v.Model(b.config, b.model.history())
        self.assertEqual(recovered.snapshot(), b.model.snapshot())
        self.assertEqual(recovered.apply(e), b.model.apply(e))

    def test_mutable_results_do_not_escape_owned_history(self):
        b = Builder()
        result = b.revise()
        before = b.model.snapshot()
        result['current']['id'] = 'mutated'
        history = b.model.history()
        history[0]['request']['idempotency'] = 'mutated'
        status = b.model.status()
        status['operation']['id'] = 'mutated'
        self.assertEqual(b.model.snapshot(), before)

    def test_transformation_cannot_accept_generic_observation_writer(self):
        b = Builder(transformation=True)
        upstream = b.prepare_transformation()
        b.revise(artifacts=b.artifacts(), transformation=b.transformation_proof(upstream, False))
        b.complete_transformation(upstream)
        outputs = copy.deepcopy(b.upstream.outputs)
        b.observations.append(b.semantic(outputs=outputs))
        b.physical()
        data = dict(operation=b.operation, previous=None, outputs=outputs,
            observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
            cancellation=None)
        self.reject(b, b.envelope('decide', data=data, artifacts=b.artifacts(),
                    transformation=b.transformation_proof(upstream)),
                    'competing-transformation-writer')

    def test_independent_eligibility_withdrawal_blocks_old_positive(self):
        b = Builder()
        b.prepare_generic_output(eligibility_required=True)
        b.revise(artifacts=b.artifacts())
        output = b.materialize_generic_output()
        b.observations.append(b.semantic(outputs=[output]))
        b.physical()
        check = b.eligibility_check(output)
        proof = b.artifacts()
        proof['checks'] = [check]
        data = dict(operation=b.operation, previous=None, outputs=[output],
            observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
            cancellation=None)
        first = b.decide(data=data, artifacts=proof)
        self.assertEqual(b.model.resolve(first['decision'])['outcome'], 'completed')
        revoked = b.artifact_model.apply(b.artifact_builder.envelope('eligibility',
            subject=output['subject'], expected=check['request']['eligibility'],
            outcome='not_eligible', purpose=b.config['purpose']))
        self.assertEqual(revoked['eligibility']['revision'], '2')
        later = b.artifacts()
        later['checks'] = [check]
        data['previous'] = b.completion
        self.reject(b, b.envelope('decide', data=data, artifacts=later),
                    'eligibility-not-current')

    def test_loss_and_omission_are_explicit_and_ordered(self):
        b = Builder()
        source = b.prepare_generic_output()
        b.body.update(omissions=[source], lossiness='lossy', loss_reason='source omitted by policy')
        b.revise(artifacts=b.artifacts())
        output = b.materialize_generic_output()
        output.update(source_order=[], omissions=[source], lossiness='lossy')
        b.observations.append(b.semantic(outputs=[output]))
        b.physical()
        data = dict(operation=b.operation, previous=None, outputs=[output],
            observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
            cancellation=None)
        result = b.decide(data=data, artifacts=b.artifacts())
        self.assertEqual(b.model.resolve(result['decision'])['outcome'], 'completed')
        invalid = Builder()
        source = invalid.prepare_generic_output()
        invalid.body['omissions'] = [source]
        self.reject(invalid, invalid.envelope(artifacts=invalid.artifacts()),
                    'loss-declaration')

    def test_artifact_history_rollback_fails_closed(self):
        b = Builder()
        b.prepare_generic_output()
        b.revise(artifacts=b.artifacts())
        b.materialize_generic_output()
        b.physical()
        proof = b.artifacts()
        proof['history'] = []
        self.reject(b, b.envelope('decide', artifacts=proof), 'artifact-history-rollback')

    def test_pending_effects_require_explicit_reconciliation_and_full_prefix(self):
        b = Builder()
        b.revise()
        b.observations.append(b.semantic())
        b.physical('unknown', 'possibly_dispatched', 'unknown')
        first = b.decide()
        self.assertEqual(b.model.resolve(first['decision'])['outcome'], 'unresolved')
        b.physical()
        second = b.decide()
        self.assertEqual(b.model.resolve(second['decision'])['outcome'], 'unresolved')
        old_prefix = b.envelope('decide', data=dict(operation=b.operation, previous=b.completion,
            outputs=[], observations=copy.deepcopy(b.observations), dispatch=b.dispatch[:1],
            cancellation=None))
        self.reject(b, old_prefix, 'dispatch-history-rollback')
        b.physical(reconciliation=ext('dispatch-reconciliation-record', 'reconcile-one'))
        third = b.decide()
        self.assertEqual(b.model.resolve(third['decision'])['outcome'], 'completed')

    def test_current_consume_does_not_resurrect_old_completed_cut(self):
        b = self.completed()
        old = b.completion
        b.observations.append(b.semantic('failed', name='later-contradiction'))
        consumed = b.model.apply(b.envelope('consume'))
        self.assertEqual(b.model.resolve(consumed['decision'])['outcome'], 'unresolved')
        self.assertEqual(b.model.status()['completion'], old)
        shortened = b.envelope('consume', data=dict(operation=b.operation, previous=old,
            outputs=[], observations=[b.observations[0]], dispatch=copy.deepcopy(b.dispatch),
            cancellation=None, completion=old))
        self.reject(b, shortened, 'semantic-history-rollback')
        current = b.decide()
        self.assertEqual(b.model.resolve(current['decision'])['outcome'], 'unresolved')
        bad = b.envelope('consume', data=dict(operation=b.operation, previous=b.completion,
            outputs=[], observations=copy.deepcopy(b.observations), dispatch=copy.deepcopy(b.dispatch),
            cancellation=None, completion=old))
        self.reject(b, bad, 'completion-current')
        still = b.model.apply(b.envelope('consume'))
        self.assertEqual(b.model.resolve(still['decision'])['outcome'], 'unresolved')

    def test_transformation_without_issued_decision_stays_unresolved(self):
        b = Builder(transformation=True)
        upstream = b.prepare_transformation()
        b.revise(artifacts=b.artifacts(), transformation=b.transformation_proof(upstream, False))
        b.physical()
        result = b.decide(artifacts=b.artifacts(),
                          transformation=b.transformation_proof(upstream, False))
        self.assertEqual(b.model.resolve(result['decision'])['outcome'], 'unresolved')

    def test_transformation_history_prefix_cannot_rollback(self):
        b = Builder(transformation=True)
        upstream = b.prepare_transformation()
        prefix = b.transformation_proof(upstream, False)
        b.revise(artifacts=b.artifacts(), transformation=prefix)
        b.complete_transformation(upstream)
        full = b.transformation_proof(upstream)
        b.physical()
        outputs = copy.deepcopy(b.upstream.outputs)
        data = dict(operation=b.operation, previous=None, outputs=outputs,
            observations=[], dispatch=copy.deepcopy(b.dispatch), cancellation=None)
        first = b.decide(data=data, artifacts=b.artifacts(), transformation=full)
        self.assertEqual(b.model.resolve(first['decision'])['outcome'], 'completed')
        data['previous'] = b.completion
        self.reject(b, b.envelope('decide', data=data, artifacts=b.artifacts(),
                    transformation=prefix), 'transformation-history-rollback')

    def test_actual_transformation_completed_reference_only(self):
        b = Builder(transformation=True)
        upstream_model = b.prepare_transformation()
        artifacts = b.artifacts()
        proof = b.transformation_proof(upstream_model, consume=False)
        b.revise(artifacts=artifacts, transformation=proof)
        self.assertIsNotNone(b.operation)
        b.complete_transformation(upstream_model)
        artifacts = b.artifacts()
        proof = b.transformation_proof(upstream_model)
        b.physical()
        outputs = copy.deepcopy(b.upstream.outputs)
        result = b.decide(data=dict(operation=b.operation, previous=None, outputs=outputs,
            observations=[], dispatch=copy.deepcopy(b.dispatch), cancellation=None),
            artifacts=artifacts, transformation=proof)
        decision = b.model.resolve(result['decision'])
        self.assertEqual(decision['outcome'], 'completed')
        self.assertEqual(decision['transformation_completion'], b.upstream.decision)
        self.assertEqual(decision['outputs'], outputs)
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))


CASES = {'generic-no-output-completed': 'test_generic_no_output_positive',
         'failed-while-effects-unknown': 'test_failed_is_conclusive_with_unknown_effects',
         'cancelled-requires-authorized-converged': 'test_cancelled_needs_authorization_and_converged_effects',
         'unknown-then-exact-successor': 'test_unknown_observation_then_exact_successor',
         'conflicting-final-observations': 'test_conflicting_final_observations_remain_unresolved',
         'possible-dispatch-stays-pending': 'test_possible_dispatch_cannot_be_promoted_by_later_succeeded_row',
         'timeout-callback-not-authority': 'test_non_authoritative_timeout_or_callback_cannot_complete',
         'exact-replay-and-conflict': 'test_exact_replay_and_payload_conflict',
         'stale-head-and-type-confusion': 'test_stale_expected_head_and_type_confusion',
         'required-artifact-output': 'test_required_artifact_output_and_source_order',
         'missing-required-output': 'test_missing_required_output_is_not_completed',
         'optional-output-absent': 'test_optional_output_may_be_absent',
         'partial-cannot-be-final': 'test_partial_output_cannot_be_relabelled_final',
         'independent-artifact-eligibility': 'test_eligibility_required_is_independently_checked',
         'source-order-bound': 'test_invalid_source_order_is_rejected_atomically',
         'lineage-parent-conflict': 'test_config_lineage_parent_conflict_is_rejected',
         'operation-mode-immutable': 'test_mode_cannot_shift_from_generic_to_transformation',
         'protected-guard-unknown-refuse': 'test_missing_and_refused_protected_guards_cannot_complete',
         'guard-chain-and-source-binding': 'test_guard_predecessor_and_protected_subject_rebinding',
         'request-input-cut-and-lf': 'test_wrong_request_input_cut_and_strict_lf',
         'atomic-crash-replay': 'test_precommit_and_postcommit_crash_replay',
         'no-mutable-state-escape': 'test_mutable_results_do_not_escape_owned_history',
         'transformation-single-writer': 'test_transformation_cannot_accept_generic_observation_writer',
         'eligibility-withdrawal-current': 'test_independent_eligibility_withdrawal_blocks_old_positive',
         'explicit-omission-and-loss': 'test_loss_and_omission_are_explicit_and_ordered',
         'artifact-history-prefix': 'test_artifact_history_rollback_fails_closed',
         'pending-effects-reconciliation': 'test_pending_effects_require_explicit_reconciliation_and_full_prefix',
         'current-consume-no-resurrection': 'test_current_consume_does_not_resurrect_old_completed_cut',
         'transformation-no-decision': 'test_transformation_without_issued_decision_stays_unresolved',
         'transformation-history-prefix': 'test_transformation_history_prefix_cannot_rollback',
         'actual-transformation-completed-reference-only': 'test_actual_transformation_completed_reference_only'}


def run_cases():
    expected = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    assert expected == list(CASES)
    tests = CompletionTests()
    for name in CASES.values(): getattr(tests, name)()
    return dict(cases=len(CASES), **v.NO_GRANTS)
