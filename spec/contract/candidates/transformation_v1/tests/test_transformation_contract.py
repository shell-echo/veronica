"""Independent synthetic owner assertions and adversarial F02.5 obligations."""
import copy
import socket
import sys
import unittest
from unittest.mock import patch
import validate_transformation as v

sys.modules['validate_artifact'] = v.artifact
sys.modules['validate_provider'] = v.provider
a = v.launcher.load_checked('_ct12_artifact_fixtures', v.ROOT.parent / 'artifact_v1/tests/test_artifact_contract.py',
    '77324aa8ccb2a26c9642bc0c92da24acf13867c530b19772d1537cfa656378e6')
p = v.launcher.load_checked('_ct12_provider_fixtures', v.ROOT.parent / 'provider_v1/tests/test_provider_contract.py',
    '261dca4c0ec1ebe6080f1b5a06063d8b48b7d58dfc8e604ec214f00568b2ea5d')
c, ext = v.c, a.ext
SCHEMAS = v.Schemas()
ROLES = ('classification', 'privacy', 'lifecycle', 'export', 'content-safety',
         'interpretation', 'scan', 'trust-boundary', 'opaque-pass-through',
         'data-handling', 'authorization')


class Builder:
    def __init__(self):
        self.a, self.am = a.Builder(), v.artifact.Model(schemas=SCHEMAS.artifact)
        self.p = p.fixture('binding.use')
        self.p.request.update(actor=v.actor_reference(a.actor()), consumer=v.actor_reference(a.actor()),
                              consumer_scope=self.p.cap.ref('scope', 'surface-scope'))
        self.source = self.am.apply(self.a.envelope(target='input'))['subject']
        self.intent = dict(sources=[self.source], targets=[dict(name='output', previous=None, required=True, media='text/plain')],
            semantics='derive report preserving declared source order', omissions=[], lossiness='lossless', loss_reason=None,
            surface=copy.deepcopy(self.p.request['surface']), provider=self.p.ref('provider-binding'))
        self.records, self.current, self.sequence = [], [], 0
        self.revision, self.decision, self.transport = None, None, None
        self.outputs = []

    def sign(self, e, overrides=None):
        e = copy.deepcopy(e)
        e['facts']['records'] = [r for r in e['facts']['records'] if r['ref']['kind'] != 'predicate']
        e['facts']['current'] = [r for r in e['facts']['current'] if r['kind'] != 'predicate']
        q = e['request']
        q['input_cut'] = v.input_cut(e)
        refs = []
        for role in ROLES:
            body = dict(issuer='BP03', role=role, request_digest=c.digest(q), upstream=refs.copy(), outcome='permit')
            if overrides and role in overrides:
                body.update(overrides[role] if type(overrides[role]) is dict else {'outcome': overrides[role]})
            row = c.record('predicate', c.digest(q) + '-' + role, body)
            e['facts']['records'].append(row)
            e['facts']['current'].append(row['ref'])
            refs.append(row['ref'])
        e['proofs'] = refs
        e['payload_digest'] = v.payload_digest(e)
        return e

    def envelope(self, operation='revise', overrides=None, **fields):
        self.sequence += 1
        q = dict(issuer='BP02', actor=a.actor(), scope=a.boundary(), purpose='use exact capability',
                 name='report-transformation', idempotency='ct12-request-' + str(self.sequence), operation=operation)
        if operation == 'revise':
            q.update(expected=self.revision, intent=copy.deepcopy(self.intent))
        elif operation == 'decide':
            q.update(revision=self.revision, expected=self.decision, outcome='completed', reason='BP02 validated all required result obligations',
                     outputs=copy.deepcopy(self.outputs), transport=self.transport)
        else:
            q.update(revision=self.revision, decision=self.decision)
        q.update(fields)
        data = dict(records=copy.deepcopy(self.a.records), current=copy.deepcopy(self.a.current), lineage=copy.deepcopy(self.a.lineage))
        return self.sign(dict(request=q, proofs=[], facts=dict(records=copy.deepcopy(self.records), current=copy.deepcopy(self.current)),
                              artifacts=self.am.history(), content=data, provider=self.p.envelope()), overrides)

    def create(self, m):
        result = m.apply(self.envelope())
        self.revision = result['revision']
        return result

    def observe(self, outcome='succeeded', disposition='dispatched'):
        previous = self.transport
        if previous and next(r['payload']['operation'] for r in self.records if r['ref'] == previous) != self.revision:
            previous = None
        number = str(int(previous['revision']) + 1) if previous else '1'
        body = dict(issuer='BP04', operation=self.revision, attempt=ext('attempt', self.revision['id'] + self.revision['revision']),
                    provider=self.intent['provider'], inputs_digest=c.digest(self.intent), disposition=disposition, outcome=outcome,
                    source_decision=ext('bp04-outcome', self.revision['digest'] + '-' + number),
                    observations=[ext('protected-observation', 'transport-' + number)], previous=previous)
        row = c.record('transport', c.digest(['ct12.transport', self.revision]), body, number)
        self.records.append(row)
        self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        self.transport = row['ref']
        return row['ref']

    def output(self, target='output', partial=False, **changes):
        name = 'output-source-' + str(len(self.a.records))
        ref = self.a.add_source(b'derived report', name=name)
        row = next(r for r in self.a.records if r['ref'] == ref)
        body = copy.deepcopy(row['payload'])
        body.update(lineage=copy.deepcopy(self.a.records[0]['payload']['lineage']), producer=v.producer_reference(self.revision))
        body.update(changes)
        new = c.record('source', ref['id'], body)
        self.a.records[self.a.records.index(row)] = new
        self.a.current = [new['ref'] if r == ref else r for r in self.a.current]
        self.a.source = new['ref']
        target_spec = next(t for t in self.intent['targets'] if t['name'] == target)
        result = self.am.apply(self.a.envelope(target=target, expected=target_spec['previous']))
        output = dict(target=target, subject=result['subject'], partial=partial,
                      source_order=[r for r in self.intent['sources'] if r not in self.intent['omissions']],
                      omissions=copy.deepcopy(self.intent['omissions']), lossiness=self.intent['lossiness'])
        self.outputs.append(output)
        return output

    def complete(self, m, **fields):
        result = m.apply(self.envelope('decide', **fields))
        self.decision = result['decision']
        return result


def ready(complete=True):
    b, m = Builder(), v.Model(schemas=SCHEMAS)
    b.create(m)
    b.output()
    b.observe()
    if complete:
        b.complete(m)
    return b, m


CASE_METHODS = {
    'exact-required-outputs-bp02-completion': 'test_complete_then_consume_no_grants',
    'observations-cannot-issue-completion': 'test_observations_are_not_authority',
    'unknown-transport-needs-reconciliation': 'test_unknown_transport_and_successor',
    'input-and-current-drift-refused': 'test_source_current_drift',
    'same-key-different-payload-conflicts': 'test_idempotency_conflict',
    'partial-artifact-is-not-final': 'test_partial_output_retained',
    'revocation-preserves-history': 'test_revocation_and_historical_replay',
    'restart-replays-immutable-history': 'test_recovery',
}


def run_cases():
    expected = v.common.read_json(v.ROOT / 'fixtures/cases.json')
    assert expected['cases'] == list(CASE_METHODS)
    tests = TransformationTests()
    for method in CASE_METHODS.values():
        getattr(tests, method)()
    return dict(cases=len(CASE_METHODS), **v.NO_GRANTS)


class TransformationTests(unittest.TestCase):
    def reject(self, m, e, code=None, consume=False):
        before, history, original = m.snapshot(), m.history(), copy.deepcopy(e)
        with self.assertRaises(v.Rejection) as caught:
            (m.consume if consume else m.apply)(e)
        if code:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(m.snapshot(), before)
        self.assertEqual(m.history(), history)
        self.assertEqual(e, original)

    def test_source_catalog(self):
        v.check_source()

    def test_offline_scenarios(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            self.assertEqual(run_cases()['cases'], 8)

    def test_complete_then_consume_no_grants(self):
        b, m = ready()
        decision = m.resolve(b.decision, 'completion')
        self.assertEqual(decision['outcome'], 'completed')
        self.assertEqual(decision['source_cut'], [b.source])
        self.assertEqual(len(decision['outputs']), 1)
        before = m.snapshot()
        out = m.consume(b.envelope('consume'))
        self.assertTrue(out['completion_prerequisites_conformant'])
        self.assertFalse(any(out[k] for k in v.NO_GRANTS))
        self.assertEqual(m.snapshot(), before)
        self.assertEqual(b.am.snapshot()['eligibility'], [])

    def test_observations_are_not_authority(self):
        b, m = ready(False)
        for issuer in ('Provider', 'parser', 'decoder', 'model', 'Tool', 'stream-close', 'timeout',
                       'exception', 'process-exit', 'callback', 'receipt', 'delivery', 'telemetry', 'historical-success'):
            self.reject(m, b.envelope('decide', issuer=issuer), 'schema')
        self.assertEqual(m.snapshot()['decisions'], [])
        e = b.envelope('decide')
        e['request']['transport'] = ext('protected-observation')
        self.reject(m, b.sign(e), 'schema')

    def test_unknown_transport_and_successor(self):
        b, m = ready(False)
        b.observe('unknown', 'possibly_dispatched')
        for outcome in ('completed', 'failed', 'cancelled'):
            self.reject(m, b.envelope('decide', outcome=outcome), 'transport-unresolved')
        b.complete(m, outcome='unresolved', reason='BP04 transport knowledge unknown')
        prior = b.decision
        self.reject(m, b.envelope('consume'), 'not-completed', True)
        b.observe()
        b.complete(m)
        self.assertEqual(m.resolve(b.decision, 'completion')['previous'], prior)
        self.assertEqual(m.resolve(prior, 'completion')['outcome'], 'unresolved')

    def test_partial_output_retained(self):
        b, m = ready(False)
        b.outputs[0]['partial'] = True
        self.reject(m, b.envelope('decide'), 'partial-not-final')
        b.complete(m, outcome='unresolved')
        self.assertTrue(m.resolve(b.decision, 'completion')['outputs'][0]['partial'])
        self.assertEqual(b.am.snapshot()['eligibility'], [])

    def test_partial_revision_cannot_be_relabelled_final(self):
        b, m = ready(False)
        b.outputs[0]['partial'] = True
        b.complete(m, outcome='unresolved')
        b.outputs[0]['partial'] = False
        self.reject(m, b.envelope('decide'), 'output-classification-rebind')
        partial = b.outputs[0]['subject']
        b.intent['targets'][0]['previous'] = partial
        b.create(m)
        b.outputs = []
        b.output()
        b.observe()
        b.decision = None
        b.complete(m)
        self.assertNotEqual(m.resolve(b.decision, 'completion')['outputs'][0]['subject'], partial)

    def test_existing_target_expected_revision(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.intent['targets'][0].update(name='input', previous=None)
        self.reject(m, b.envelope(), 'target-expected-current')
        b.intent['targets'][0]['previous'] = b.source
        b.create(m)
        b.output('input')
        b.observe()
        b.complete(m)

    def test_output_current_artifact_revision(self):
        b, m = ready(False)
        b.am.apply(b.a.envelope(target='output', expected=b.outputs[0]['subject']))
        self.reject(m, b.envelope('decide'), 'output-not-current')

    def test_malformed_nested_provider_fails_closed(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        e['provider'] = {}
        self.reject(m, b.sign(e), 'container-shape')

    def test_missing_required_output(self):
        b, m = ready(False)
        self.reject(m, b.envelope('decide', outputs=[]), 'required-output-missing')

    def test_multiple_required_output_order(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.intent['targets'].append(dict(name='second', previous=None, required=True, media='text/plain'))
        b.create(m)
        b.output()
        b.observe()
        self.reject(m, b.envelope('decide'), 'required-output-missing')
        b.output('second')
        self.reject(m, b.envelope('decide', outputs=list(reversed(b.outputs))), 'output-order')
        b.complete(m)

    def test_explicit_lossy_and_omissions(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.intent.update(omissions=[b.source], lossiness='lossy', loss_reason='authorized full redaction')
        b.create(m)
        b.output()
        b.observe()
        b.complete(m)
        self.assertEqual(m.resolve(b.decision, 'completion')['outputs'][0]['omissions'], [b.source])

    def test_lossless_cannot_omit(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.intent['omissions'] = [b.source]
        self.reject(m, b.envelope(), 'undeclared-loss')
        b.intent['lossiness'] = 'lossy'
        self.reject(m, b.envelope(), 'loss-declaration')

    def test_output_order_omission_loss_drift(self):
        for field, value, code in [('source_order', [], 'source-order'), ('omissions', [ext('source')], 'output-loss'), ('lossiness', 'lossy', 'output-loss')]:
            b, m = ready(False)
            b.outputs[0][field] = value
            self.reject(m, b.envelope('decide'), code)

    def test_output_producer_lineage_representation(self):
        for change, code in [(dict(producer=ext('producer-operation')), 'output-producer'),
                             (dict(lineage=[ext('source-lineage', 'other')]), 'output-lineage'),
                             (dict(observed_media='application/json'), 'output-representation')]:
            b, m = Builder(), v.Model(schemas=SCHEMAS)
            b.create(m)
            b.output(**change)
            b.observe()
            self.reject(m, b.envelope('decide'), code)

    def test_source_current_drift(self):
        b, m = ready(False)
        b.a.add_source(b'new source', name='source-one', previous=b.a.records[0]['ref'])
        self.reject(m, b.envelope('decide'), 'stale-reference')

    def test_source_scope_and_actor(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        self.reject(m, b.envelope(actor=a.actor('two')), 'actor-lineage')
        self.reject(m, b.envelope(scope=a.boundary('two'), actor=a.actor('two')), 'provider-actor')
        b.a.lineage['authenticated_actors'] = []
        self.reject(m, b.envelope())

    def test_non_artifact_source_is_admitted_content(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.intent['sources'] = [b.a.records[0]['ref']]
        b.create(m)
        b.output()
        b.observe()
        b.complete(m)

    def test_cross_lineage_successor(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.create(m)
        other = b.a.add_source(b'other', name='other-lineage')
        b.intent['sources'] = [other]
        self.reject(m, b.envelope(), 'source-cross-lineage')

    def test_expected_revision_and_completion_races(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.create(m)
        self.reject(m, b.envelope(expected=None), 'operation-expected-current')
        old = b.revision
        b.create(m)
        self.assertEqual(m.resolve(b.revision, 'transformation-revision')['previous'], old)
        b.output()
        b.observe()
        self.reject(m, b.envelope('decide', revision=old), 'operation-not-current')
        b.complete(m)
        self.reject(m, b.envelope('decide', expected=None), 'completion-expected-current')

    def test_idempotency_exact_replay(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        first = m.apply(e)
        self.assertEqual(first, m.apply(copy.deepcopy(e)))
        self.assertEqual(len(m.history()), 1)

    def test_idempotency_conflict(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        m.apply(e)
        for field, value in [('semantics', 'different meaning'), ('sources', [b.a.records[0]['ref']]),
                             ('targets', [dict(name='other', previous=None, required=True, media='text/plain')])]:
            changed = copy.deepcopy(e)
            changed['request']['intent'][field] = value
            self.reject(m, b.sign(changed), 'idempotency-conflict')

    def test_all_bp03_roles_fail_closed(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        for role in ROLES:
            for outcome in ('refuse', 'unknown'):
                self.reject(m, b.envelope(overrides={role: outcome}), 'predicate-not-permit')

    def test_conflicting_current_predicate(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        body = copy.deepcopy(e['facts']['records'][0]['payload'])
        body['outcome'] = 'refuse'
        row = c.record('predicate', 'conflict', body)
        e['facts']['records'].append(row)
        e['facts']['current'].append(row['ref'])
        self.reject(m, e, 'ambiguous-predicate')

    def test_proof_order_missing_stale(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        e['proofs'].reverse()
        e['payload_digest'] = v.payload_digest(e)
        self.reject(m, e, 'predicate-binding')
        e = b.envelope()
        e['proofs'].pop()
        e['payload_digest'] = v.payload_digest(e)
        self.reject(m, e, 'predicate-closure')
        e = b.envelope()
        e['facts']['current'].pop()
        self.reject(m, e, 'stale-reference')

    def test_provider_real_adapter_and_scope(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.p.request['consumer_scope'] = b.p.cap.ref('scope', 'consumer-scope')
        self.reject(m, b.envelope(), 'provider-scope')
        b.p.request['consumer_scope'] = b.p.cap.ref('scope', 'surface-scope')
        b.intent['provider'] = ext('provider-binding')
        self.reject(m, b.envelope(), 'provider-binding')

    def test_revocation_and_historical_replay(self):
        b, m = ready()
        old = m.history()[-1]
        p.advance_lifecycle(b.p, 'refuse')
        self.reject(m, b.envelope('consume'), 'lifecycle-not-permit', True)
        self.reject(m, b.envelope(), 'lifecycle-not-permit')
        before = m.snapshot()
        self.assertEqual(m.apply(old)['decision'], b.decision)
        self.assertEqual(before, m.snapshot())

    def test_fresh_action_cannot_reuse_old_predicates(self):
        b, m = ready()
        e, old = b.envelope('consume'), m.history()[-1]
        e['facts'] = old['facts']
        e['proofs'] = old['proofs']
        e['request']['input_cut'] = v.input_cut(e)
        e['payload_digest'] = v.payload_digest(e)
        self.reject(m, e, 'predicate-binding', True)

    def test_negative_successor_does_not_rewrite_completed(self):
        b, m = ready()
        first = b.decision
        b.complete(m, outcome='failed', reason='BP02 result requirement no longer met')
        self.assertEqual(m.resolve(first, 'completion')['outcome'], 'completed')
        self.reject(m, b.envelope('consume', decision=first), 'completion-not-current', True)
        self.reject(m, b.envelope('consume'), 'not-completed', True)

    def test_failed_cancelled_are_explicit_bp02(self):
        for outcome in ('failed', 'cancelled'):
            b, m = Builder(), v.Model(schemas=SCHEMAS)
            b.create(m)
            b.observe(outcome)
            b.complete(m, outcome=outcome, outputs=[])
            self.assertEqual(m.resolve(b.decision, 'completion')['outcome'], outcome)

    def test_optional_absent_target_drift_blocks_decision(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.intent['targets'].append(dict(name='optional', previous=None, required=False, media='text/plain'))
        b.create(m)
        b.am.apply(b.a.envelope(target='optional'))
        b.output()
        b.observe()
        for outcome in ('completed', 'failed', 'cancelled', 'unresolved'):
            self.reject(m, b.envelope('decide', outcome=outcome), 'target-expected-current')

    def test_optional_target_drift_blocks_current_consumption(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.intent['targets'].append(dict(name='optional', previous=None, required=False, media='text/plain'))
        b.create(m)
        b.output()
        b.observe()
        b.complete(m)
        self.assertTrue(m.consume(b.envelope('consume'))['fixture_conformant'])
        b.am.apply(b.a.envelope(target='optional'))
        self.reject(m, b.envelope('consume'), 'target-expected-current', True)

    def test_optional_existing_target_drift_blocks_decision(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        prior = b.am.apply(b.a.envelope(target='optional'))['subject']
        b.intent['targets'].append(dict(name='optional', previous=prior, required=False, media='text/plain'))
        b.create(m)
        b.am.apply(b.a.envelope(target='optional', expected=prior))
        b.output()
        b.observe()
        self.reject(m, b.envelope('decide'), 'target-expected-current')

    def test_transport_binding_and_invalid_combinations(self):
        for field, value, code in [('operation', ext('transformation-revision'), 'transport-identity'),
                                   ('inputs_digest', c.digest('other'), 'transport-binding'),
                                   ('disposition', 'possibly_dispatched', 'transport-combination')]:
            b, m = ready(False)
            row = b.records[-1]
            row['payload'][field] = value
            new = c.record('transport', row['ref']['id'], row['payload'])
            b.records[-1], b.current[-1], b.transport = new, new['ref'], new['ref']
            self.reject(m, b.envelope('decide'), code)

    def test_transport_stale_and_missing_history(self):
        b, m = ready(False)
        old = b.transport
        b.observe()
        self.reject(m, b.envelope('decide', transport=old), 'stale-reference')
        b.records.pop(0)
        self.reject(m, b.envelope('decide'), 'transport-history')

    def test_recovery(self):
        b, m = ready()
        restored = v.Model(m.history(), SCHEMAS)
        self.assertEqual(restored.snapshot(), m.snapshot())
        self.assertTrue(restored.consume(b.envelope('consume'))['fixture_conformant'])
        for history in [list(reversed(m.history())), m.history() + [m.history()[0]]]:
            with self.assertRaises(v.Rejection):
                v.Model(history, SCHEMAS)

    def test_artifact_history_cannot_be_omitted(self):
        b, m = ready()
        e = b.envelope('consume')
        e['artifacts'] = e['artifacts'][:1]
        self.reject(m, b.sign(e), 'artifact-history-rollback', True)

    def test_digest_length_and_history_rebind(self):
        b, m = ready(False)
        for field, value in [('content_length', 1), ('content_digest', c.digest('wrong'))]:
            e = b.envelope('decide')
            row = e['content']['records'][-1]
            row['payload'][field] = value
            replacement = c.record('source', row['ref']['id'], row['payload'])
            e['content']['records'][-1] = replacement
            e['content']['current'][-1] = replacement['ref']
            self.reject(m, b.sign(e), 'reference-rebind')

    def test_detached_state(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        out = m.apply(e)
        before = m.snapshot()
        out['records'][0]['payload']['request']['name'] = 'changed'
        e['request']['name'] = 'changed'
        journal = m.history()
        journal[0]['request']['name'] = 'changed'
        self.assertEqual(m.snapshot(), before)
        self.assertEqual(m.history()[0]['request']['name'], 'report-transformation')

    def test_closed_shapes_bounds_and_canonical_names(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        for name in ('*', 'latest', 'current', 'e\u0301'):
            self.reject(m, b.envelope(name=name))
        e = b.envelope()
        e['request']['dispatch'] = True
        self.reject(m, e, 'schema')
        e = b.envelope()
        e['artifacts'] *= 33
        self.reject(m, e, 'schema')
        with self.assertRaises(v.Rejection):
            v.Model([b.envelope()] * 17, SCHEMAS)

    def test_whitespace_and_case_identity_preserved(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        names = ['report', ' report ', 'Report']
        refs = [m.apply(b.envelope(name=name))['revision'] for name in names]
        self.assertEqual(len({r['id'] for r in refs}), 3)


if __name__ == '__main__':
    unittest.main()
