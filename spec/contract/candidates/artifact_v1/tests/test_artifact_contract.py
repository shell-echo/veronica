"""Synthetic owners and adversarial Artifact requirements; no real effects."""
import copy
import hashlib
import socket
import unittest
from unittest.mock import patch
import validate_artifact as v

c = v.c
SCHEMAS = v.Schemas()
ROLES = ('classification', 'privacy', 'lifecycle', 'export', 'content-safety',
         'interpretation', 'scan', 'data-handling', 'authorization')


def ext(kind, name='fixture'):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


def boundary(suffix='one'):
    return {'kind': 'tenant', **{k: ['ct02.fixture.' + k, 'fixture.owner', k + '-' + suffix]
        for k in ('business_application', 'client_application', 'tenant')}}


def actor(suffix='one'):
    return {**boundary(suffix), 'kind': 'tenant_principal',
            'principal': ['ct02.fixture.principal', 'fixture.owner', 'principal-' + suffix]}


def lineage():
    kinds = ['business_application', 'client_application', 'tenant', 'principal',
             'client_application_service_principal', 'veronica_service_actor']
    nodes = []
    for suffix in ('one', 'two'):
        previous = None
        for kind in kinds[:4]:
            identity = ['ct02.fixture.' + kind, 'fixture.owner', kind + '-' + suffix]
            node = dict(kind=kind, identity=identity)
            if previous is not None:
                node['parent'] = previous
            nodes.append(node)
            previous = identity
    return dict(namespace_owners={k: ['fixture.owner'] for k in kinds}, nodes=nodes,
                governed_services=[], authenticated_actors=[{'kind': 'tenant_principal', 'identity': actor(x)['principal']} for x in ('one', 'two')], retired=[])


class Builder:
    def __init__(self):
        self.records, self.current, self.sequence = [], [], 0
        self.lineage = lineage()
        self.source = self.add_source()

    def add_source(self, raw=b'Artifact content\n', name='source-one', previous=None,
                   scope=None, source_name=None):
        revision = str(int(previous['revision']) + 1) if previous else '1'
        p = dict(scope=scope or boundary(), content_hex=raw.hex(),
                 content_digest='sha256:' + hashlib.sha256(raw).hexdigest(), content_length=len(raw),
                 declared_media='text/plain', observed_media=None,
                 lineage=[ext('source-lineage', name)], source=ext('immutable-content', source_name or name + '-' + revision),
                 producer=ext('producer-operation', name + '-' + revision), previous=previous)
        row = c.record('source', name, p, revision)
        self.records.append(row)
        self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        return copy.deepcopy(row['ref'])

    def envelope(self, operation='promote', overrides=None, **fields):
        self.sequence += 1
        q = dict(operation=operation, actor=actor(), scope=boundary(), purpose='deliver report',
                 idempotency='request-' + str(self.sequence))
        if operation == 'promote':
            q.update(source=self.source, target='report', expected=None)
        elif operation == 'eligibility':
            q.update(expected=None, outcome='eligible', reason='current policy evaluation')
        else:
            q.update(recipient=ext('recipient'), destination=ext('delivery-destination'))
        q.update(fields)
        data = copy.deepcopy(dict(records=self.records, current=self.current, lineage=self.lineage))
        q['input_cut'] = v.input_cut(data)
        return self.sign(dict(database=data, request=q, proofs=[]), overrides)

    def sign(self, e, overrides=None):
        e = copy.deepcopy(e)
        data, q = e['database'], e['request']
        data['records'] = [r for r in data['records'] if r['ref']['kind'] != 'predicate']
        data['current'] = [r for r in data['current'] if r['kind'] != 'predicate']
        q['input_cut'] = v.input_cut(data)
        refs = []
        for role in ROLES:
            p = dict(issuer='BP03', role=role, request_digest=c.digest(q), upstream=refs.copy(), outcome='permit')
            if overrides and role in overrides:
                p.update(overrides[role] if type(overrides[role]) is dict else {'outcome': overrides[role]})
            row = c.record('predicate', c.digest(q) + '-' + role, p)
            data['records'].append(row)
            data['current'].append(row['ref'])
            refs.append(row['ref'])
        e['proofs'] = refs
        e['payload_digest'] = v.payload_digest(e)
        return e


def ready():
    b, m = Builder(), v.Model(schemas=SCHEMAS)
    promoted = m.apply(b.envelope())
    decision = m.apply(b.envelope('eligibility', subject=promoted['subject']))
    return b, m, promoted, decision


def run_cases():
    cases = v.common.read_json(v.ROOT / 'fixtures/cases.json')
    expected = ['promotion-is-not-eligibility', 'equal-bytes-separate-lineages',
                'scan-and-storage-non-authority', 'withdrawal-blocks-old-positive',
                'idempotent-promotion-conflict', 'transformed-output-fresh-eligibility',
                'replay-recovery', 'delivery-is-separate']
    assert cases['cases'] == expected
    tests = ArtifactTests()
    for method in [tests.test_promotion_is_separate, tests.test_equal_bytes_distinct_lineage,
                   tests.test_scan_alone_cannot_deliver, tests.test_withdrawal_blocks_old_positive,
                   tests.test_idempotency_conflict, tests.test_new_version_needs_fresh_eligibility,
                   tests.test_recovery_replays_history, tests.test_delivery_no_side_effect]:
        method()
    return dict(cases=len(expected), **v.NO_GRANTS)


class ArtifactTests(unittest.TestCase):
    def reject(self, m, e, code=None, consume=False):
        before, journal, supplied = m.snapshot(), m.history(), copy.deepcopy(e)
        with self.assertRaises(v.Rejection) as error:
            (m.consume if consume else m.apply)(e)
        if code:
            self.assertEqual(error.exception.code, code)
        self.assertEqual(m.snapshot(), before)
        self.assertEqual(m.history(), journal)
        self.assertEqual(e, supplied)

    def test_source_catalog(self):
        v.check_source()

    def test_all_cases_offline(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            self.assertEqual(run_cases()['cases'], 8)

    def test_promotion_is_separate(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        out = m.apply(b.envelope())
        self.assertEqual([r['ref']['kind'] for r in out['records']], ['artifact', 'promotion', 'artifact-revision'])
        self.assertIsNone(out['eligibility'])
        self.assertEqual(m.snapshot()['eligibility'], [])
        p = m.resolve(out['subject'], 'artifact-revision')
        self.assertEqual(p['content_digest'], 'sha256:' + hashlib.sha256(b'Artifact content\n').hexdigest())
        self.assertEqual(p['content_length'], 17)
        self.assertNotEqual(p['artifact']['id'], out['subject']['id'])
        self.assertEqual(p['creation_decision']['kind'], 'promotion')

    def test_equal_bytes_distinct_lineage(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        first = m.apply(b.envelope())
        second = m.apply(b.envelope(target='independent-report'))
        a, z = [m.resolve(x['subject'], 'artifact-revision') for x in (first, second)]
        self.assertEqual(a['content_digest'], z['content_digest'])
        self.assertNotEqual(a['artifact'], z['artifact'])
        self.assertEqual(len(m.snapshot()['versions']), 2)

    def test_scan_alone_cannot_deliver(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        q = b.envelope('delivery.check', subject=ext('artifact-revision'), eligibility=ext('eligibility'))
        self.reject(m, q, 'unresolved-artifact', True)
        for kind in ('object-path', 'url', 'provider-file', 'upload-receipt', 'cache', 'scan-pass'):
            q = b.envelope(source=ext(kind))
            self.reject(m, q, 'schema')

    def test_withdrawal_blocks_old_positive(self):
        b, m, p, d = ready()
        old_journal = m.history()
        negative = m.apply(b.envelope('eligibility', subject=p['subject'], expected=d['eligibility'],
                                      outcome='not_eligible', reason='withdrawal', overrides={'lifecycle': 'refuse'}))
        before = m.snapshot()
        self.assertEqual(m.apply(old_journal[1]), d)
        self.assertEqual(before, m.snapshot())
        self.reject(m, b.envelope('delivery.check', subject=p['subject'], eligibility=d['eligibility']), 'eligibility-not-current', True)
        self.reject(m, b.envelope('delivery.check', subject=p['subject'], eligibility=negative['eligibility']), 'not-eligible', True)
        self.assertEqual(m.resolve(d['eligibility'], 'eligibility')['outcome'], 'eligible')

    def test_each_negative_reason(self):
        for reason in ('quarantine', 'withdrawal', 'expiry', 'later-security-finding', 'retention-expiry', 'deletion', 'source-revocation'):
            with self.subTest(reason=reason):
                b, m, p, d = ready()
                out = m.apply(b.envelope('eligibility', subject=p['subject'], expected=d['eligibility'], outcome='not_eligible', reason=reason))
                self.assertEqual(out['eligibility']['revision'], '2')
                self.reject(m, b.envelope('delivery.check', subject=p['subject'], eligibility=out['eligibility']), 'not-eligible', True)

    def test_idempotent_exact_replay(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        first = m.apply(e)
        before = m.snapshot()
        self.assertEqual(first, m.apply(copy.deepcopy(e)))
        self.assertEqual(before, m.snapshot())
        self.assertEqual(len(m.history()), 1)

    def test_idempotency_conflict(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        m.apply(e)
        changed = copy.deepcopy(e)
        changed['request']['target'] = 'other'
        self.reject(m, b.sign(changed), 'idempotency-conflict')

    def test_competing_absent_target(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        m.apply(b.envelope())
        self.reject(m, b.envelope(), 'artifact-expected-current')

    def test_new_version_needs_fresh_eligibility(self):
        b, m, p, d = ready()
        b.source = b.add_source(b'transformed', previous=b.source)
        new = m.apply(b.envelope(expected=p['subject']))
        self.assertNotEqual(new['subject'], p['subject'])
        self.assertEqual(m.resolve(new['subject'], 'artifact-revision')['previous'], p['subject'])
        self.reject(m, b.envelope('delivery.check', subject=new['subject'], eligibility=d['eligibility']), 'eligibility-not-current', True)
        new_d = m.apply(b.envelope('eligibility', subject=new['subject']))
        self.assertTrue(m.consume(b.envelope('delivery.check', subject=new['subject'], eligibility=new_d['eligibility']))['fixture_conformant'])

    def test_recovery_replays_history(self):
        b, m, p, d = ready()
        restored = v.Model(m.history(), SCHEMAS)
        self.assertEqual(restored.snapshot(), m.snapshot())
        self.assertTrue(restored.consume(b.envelope('delivery.check', subject=p['subject'], eligibility=d['eligibility']))['fixture_conformant'])
        self.assertEqual(restored.apply(m.history()[0]), m.apply(m.history()[0]))

    def test_recovery_rejects_reordered_or_duplicate_history(self):
        b, m, p, d = ready()
        for h in [list(reversed(m.history())), m.history() + [m.history()[0]]]:
            with self.assertRaises(v.Rejection):
                v.Model(h, SCHEMAS)

    def test_delivery_no_side_effect(self):
        b, m, p, d = ready()
        snapshot, history = m.snapshot(), m.history()
        out = m.consume(b.envelope('delivery.check', subject=p['subject'], eligibility=d['eligibility']))
        self.assertTrue(out['delivery_prerequisites_conformant'])
        self.assertTrue(all(out[k] is False for k in v.NO_GRANTS))
        self.assertEqual(snapshot, m.snapshot())
        self.assertEqual(history, m.history())

    def test_source_digest_length_mismatch(self):
        for field, value in [('content_digest', 'sha256:' + '0' * 64), ('content_length', 9)]:
            b, m = Builder(), v.Model(schemas=SCHEMAS)
            e = b.envelope()
            e['database']['records'][0]['payload'][field] = value
            row = e['database']['records'][0]
            replacement = c.record('source', row['ref']['id'], row['payload'])
            e['database']['records'][0] = replacement
            e['database']['current'][0] = replacement['ref']
            e['request']['source'] = replacement['ref']
            self.reject(m, b.sign(e), 'content-mismatch')

    def test_source_scope_mismatch(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.source = b.add_source(name='other-source', scope=boundary('two'))
        self.reject(m, b.envelope(), 'source-scope')

    def test_actor_lineage_and_authentication(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        self.reject(m, b.envelope(actor=actor('two')), 'actor-lineage')
        b.lineage['authenticated_actors'] = []
        self.reject(m, b.envelope(), 'authentication-unresolved')

    def test_unknown_or_negative_predicates(self):
        for role in ROLES:
            for outcome in ('refuse', 'unknown'):
                with self.subTest(role=role, outcome=outcome):
                    b, m = Builder(), v.Model(schemas=SCHEMAS)
                    self.reject(m, b.envelope(overrides={role: outcome}), 'predicate-not-permit')

    def test_negative_allows_unknown_but_needs_authorization(self):
        b, m, p, d = ready()
        e = b.envelope('eligibility', subject=p['subject'], expected=d['eligibility'], outcome='not_eligible', overrides={'scan': 'unknown'})
        self.assertEqual(m.apply(e)['eligibility']['revision'], '2')
        e = b.envelope('eligibility', subject=p['subject'], expected=m.snapshot()['eligibility'][0], outcome='not_eligible', overrides={'authorization': 'refuse'})
        self.reject(m, e, 'predicate-not-permit')

    def test_conflicting_current_assertion(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        p = copy.deepcopy(e['database']['records'][1]['payload'])
        p['outcome'] = 'refuse'
        r = c.record('predicate', 'conflicting-classification', p)
        e['database']['records'].append(r)
        e['database']['current'].append(r['ref'])
        self.reject(m, e, 'ambiguous-predicate')

    def test_proof_order_missing_and_stale(self):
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
        e['database']['current'].pop()
        self.reject(m, e, 'stale-reference')

    def test_expected_head_conflict(self):
        b, m, p, d = ready()
        self.reject(m, b.envelope('eligibility', subject=p['subject']), 'eligibility-expected-current')
        self.reject(m, b.envelope(expected=ext('artifact-revision')), 'artifact-expected-current')

    def test_content_record_immutable_across_requests(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        m.apply(b.envelope())
        b.records[0]['payload']['observed_media'] = 'application/json'
        row = b.records[0]
        replacement = c.record('source', row['ref']['id'], row['payload'])
        b.records[0] = replacement
        b.current[0] = b.source = replacement['ref']
        self.reject(m, b.envelope(target='another'), 'reference-rebind')

    def test_source_current_rollback(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        old = b.source
        b.add_source(b'new', previous=old)
        b.current[0] = old
        self.reject(m, b.envelope(), 'source-current-rollback')

    def test_stale_source_blocks_eligibility_and_delivery(self):
        b, m, p, d = ready()
        b.add_source(b'new', previous=b.source)
        self.reject(m, b.envelope('delivery.check', subject=p['subject'], eligibility=d['eligibility']), 'stale-reference', True)
        self.reject(m, b.envelope('eligibility', subject=p['subject'], expected=d['eligibility']), 'stale-reference')
        self.assertEqual(m.apply(b.envelope('eligibility', subject=p['subject'], expected=d['eligibility'], outcome='not_eligible', reason='source-revocation'))['eligibility']['revision'], '2')

    def test_input_and_payload_digests(self):
        for field, code in [('input_cut', 'input-cut'), ('payload_digest', 'payload-digest')]:
            b, m = Builder(), v.Model(schemas=SCHEMAS)
            e = b.envelope()
            (e if field == 'payload_digest' else e['request'])[field] = 'sha256:' + '0' * 64
            self.reject(m, e, code)

    def test_detached_outputs(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        out = m.apply(e)
        snapshot = m.snapshot()
        out['records'][0]['payload']['name'] = 'changed'
        e['request']['target'] = 'changed'
        history = m.history()
        history[0]['request']['target'] = 'changed'
        self.assertEqual(snapshot, m.snapshot())
        self.assertEqual(m.history()[0]['request']['target'], 'report')

    def test_closed_shapes_and_limits(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        e['request']['physical_delivery'] = True
        self.reject(m, e, 'schema')
        e = b.envelope()
        e['database']['records'] *= 20
        self.reject(m, e, 'record-count')
        e = b.envelope()
        e['database']['records'][0]['payload']['content_hex'] = '00' * 40000
        self.reject(m, e)

    def test_noncanonical_and_implicit_identity(self):
        for target in ('*', 'latest', 'current', 'e\u0301'):
            b, m = Builder(), v.Model(schemas=SCHEMAS)
            self.reject(m, b.envelope(target=target))

    def test_empty_content_allowed(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.source = b.add_source(b'', name='empty')
        out = m.apply(b.envelope())
        self.assertEqual(m.resolve(out['subject'], 'artifact-revision')['content_length'], 0)

    def test_whitespace_and_case_preserve_identity(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        refs = [m.apply(b.envelope(target=name))['subject'] for name in ('report', ' report ', 'Report')]
        self.assertEqual(len({r['id'] for r in refs}), 3)

    def test_replacing_bound_proofs_is_not_same_request(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        m.apply(e)
        # Fresh exact assertions can have the same intent but are not the same
        # complete promotion request. Rebuild the complete directed chain.
        changed = copy.deepcopy(e)
        prior = []
        for row in changed['database']['records'][1:]:
            p = copy.deepcopy(row['payload'])
            p['upstream'] = prior.copy()
            r = c.record('predicate', 'replacement-' + p['role'], p)
            row.update(r)
            prior.append(r['ref'])
        changed['proofs'] = prior
        changed['database']['current'] = [changed['request']['source']] + prior
        changed['payload_digest'] = v.payload_digest(changed)
        self.reject(m, changed, 'idempotency-conflict')

    def test_observed_source_head_cannot_roll_back_by_omission(self):
        b, m, p, d = ready()
        old = b.envelope('delivery.check', subject=p['subject'], eligibility=d['eligibility'])
        b.source = b.add_source(b'new', previous=b.source)
        m.apply(b.envelope(expected=p['subject']))
        self.reject(m, old, 'source-observed-rollback', True)

    def test_source_reference_cannot_rebind_across_lineages(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        m.apply(b.envelope())
        b.source = b.add_source(b'other', name='source-two', source_name='source-one-1')
        self.reject(m, b.envelope(target='other'), 'source-content-rebind')

    def test_history_and_envelope_resource_caps(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        with self.assertRaises(v.Rejection) as error:
            v.Model([b.envelope()] * 33, SCHEMAS)
        self.assertEqual(error.exception.code, 'history-limit')
        for i in range(35):
            b.add_source(b'x' * 8192, name='large-' + str(i))
        self.reject(m, b.envelope(), 'envelope-size')

    def test_delivery_cannot_reuse_eligibility_proofs(self):
        b, m, p, d = ready()
        old = m.history()[1]
        e = b.envelope('delivery.check', subject=p['subject'], eligibility=d['eligibility'])
        e['proofs'] = old['proofs']
        e['database'] = old['database']
        e['payload_digest'] = v.payload_digest(e)
        self.reject(m, e, 'predicate-binding', True)

    def test_prior_positive_cannot_make_new_positive(self):
        b, m, p, d = ready()
        e = b.envelope('eligibility', subject=p['subject'], expected=d['eligibility'], overrides={'scan': 'refuse'})
        self.reject(m, e, 'predicate-not-permit')


if __name__ == '__main__':
    unittest.main()
