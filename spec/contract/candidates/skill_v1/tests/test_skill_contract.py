"""Synthetic classifier evidence; tests do not parse, install or execute Skills."""
import copy
import hashlib
import socket
import unittest
from unittest.mock import patch
import validate_skill as v

c = v.c
SCHEMAS = v.Schemas()


def ext(kind, name='fixture'):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


def scope(suffix='one'):
    return {'kind': 'tenant', **{k: ['ct02.fixture.' + k, 'fixture.owner', k + '-' + suffix]
        for k in ('business_application', 'client_application', 'tenant')}}


def actor(suffix='one'):
    return {**scope(suffix), 'kind': 'tenant_principal',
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
    def __init__(self, nested=False):
        self.records, self.current, self.sequence = [], [], 0
        self.lineage = lineage()
        self.classifier = self.add('classifier', 'classifier', dict(issuer='BP02', scope=scope(),
            purpose='classify skill content', policy=ext('classification-policy'),
            engine=ext('protected-classifier'), rules=ext('classification-rules'),
            representation='governed fixture interpretation', coverage_policy='complete-closure'))
        child = self.content('embedded', b'embedded behavior') if nested else None
        self.root = self.content('root', b'Outer package claims declarative_only', [child] if child else [])
        self.entries = [dict(name='SKILL.md', content=self.root)]
        self.closure = v.ordered([self.root] + ([child] if child else []))
        self.subject, self.classification, self.evidence = None, None, []

    def add(self, kind, name, body, revision='1'):
        row = c.record(kind, name, body, revision)
        self.records.append(row)
        self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def content(self, name, raw=b'content', refs=None, revision='1', **changes):
        body = dict(scope=scope(), content_hex=raw.hex(), content_digest='sha256:' + hashlib.sha256(raw).hexdigest(),
                    content_length=len(raw), media_claim='text/plain', provenance=[ext('source-provenance', name)],
                    lineage=[ext('source-lineage', name)], references=v.ordered(refs or []))
        body.update(changes)
        return self.add('content', name, body, revision)

    def body(self, ref):
        return copy.deepcopy(next(r['payload'] for r in self.records if r['ref'] == ref))

    def sign(self, e):
        e = copy.deepcopy(e)
        e['request']['input_cut'] = v.input_cut(e['database'])
        e['payload_digest'] = c.digest(e['request'])
        return e

    def envelope(self, operation='revise', **fields):
        self.sequence += 1
        q = dict(issuer='BP02', operation=operation, actor=actor(), scope=scope(), purpose='classify skill content',
                 idempotency='request-' + str(self.sequence))
        if operation == 'revise':
            q.update(name='skill', expected=self.subject, entries=copy.deepcopy(self.entries),
                     closure=copy.deepcopy(self.closure), classifier=self.classifier)
        else:
            q.update(subject=self.subject, classifier=self.classifier, evidence=copy.deepcopy(self.evidence))
            q.update({'expected' if operation == 'classify' else 'classification': self.classification})
        q.update(fields)
        data = copy.deepcopy(dict(records=self.records, current=self.current, lineage=self.lineage))
        return self.sign(dict(database=data, request=q))

    def publish(self, model, **fields):
        result = model.apply(self.envelope(**fields))
        self.subject, self.classification = result['revision'], None
        return result

    def observe(self, behaviors=None, **changes):
        self.current = [r for r in self.current if r['kind'] != 'observation']
        self.evidence = []
        config = self.body(self.classifier)
        for ref in self.closure:
            node = self.body(ref)
            body = dict(issuer='protected-classifier', package=self.subject, subject=ref, classifier=self.classifier,
                engine=config['engine'], scope=scope(), purpose='classify skill content', content_digest=node['content_digest'],
                content_length=node['content_length'], representation=config['representation'],
                observed_references=node['references'], behavior=(behaviors or {}).get(ref['id'], 'non_executable'),
                coverage='complete', status='observed', attestation=ext('classifier-attestation', 'attestation-' + str(len(self.records))))
            body.update(changes)
            self.evidence.append(self.add('observation', 'observation-' + str(len(self.records)), body))

    def classify(self, model, **fields):
        result = model.apply(self.envelope('classify', **fields))
        self.classification = result['classification']
        return result

    def advance_classifier(self):
        old = self.classifier
        body = self.body(old)
        body['rules'] = ext('classification-rules', 'next-' + old['revision'])
        self.classifier = self.add('classifier', old['id'], body, str(int(old['revision']) + 1))
        return old


def ready(nested=False, behaviors=None, classify=True):
    b, m = Builder(nested), v.Model(schemas=SCHEMAS)
    b.publish(m)
    b.observe(behaviors)
    if classify:
        b.classify(m)
    return b, m


CASE_METHODS = {
    'closed-declarative-content-no-grants': 'test_declarative_closed_content',
    'nested-executable-not-hidden-by-wrapper': 'test_nested_executable',
    'metadata-and-observations-not-authority': 'test_metadata_cannot_prove_declarative',
    'missing-or-outside-closure-unresolved': 'test_missing_dependency_unresolved',
    'content-and-classifier-drift': 'test_classifier_drift_requires_new_decision',
    'classification-not-use-or-maturity': 'test_no_lifecycle_operations',
    'immutable-identity-and-reclassification': 'test_equal_bytes_distinct_identities',
    'replay-and-recovery': 'test_recovery',
}


def run_cases():
    assert v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases'] == list(CASE_METHODS)
    tests = SkillTests()
    for method in CASE_METHODS.values():
        getattr(tests, method)()
    return dict(cases=len(CASE_METHODS), **v.NO_GRANTS)


class SkillTests(unittest.TestCase):
    def reject(self, m, e, code=None, consume=False):
        before, history, supplied = m.snapshot(), m.history(), copy.deepcopy(e)
        with self.assertRaises(v.Rejection) as error:
            (m.consume if consume else m.apply)(e)
        if code:
            self.assertEqual(error.exception.code, code)
        self.assertEqual(m.snapshot(), before)
        self.assertEqual(m.history(), history)
        self.assertEqual(e, supplied)

    def outcome(self, b, m, expected_outcome, **fields):
        result = b.classify(m, **fields)
        self.assertEqual(result['outcome'], expected_outcome)
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))
        return m.resolve(result['classification'], 'skill-classification')

    def test_source_catalog(self):
        v.check_source()

    def test_offline_scenarios(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            self.assertEqual(run_cases()['cases'], 8)

    def test_creation_is_not_classification(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        result = b.publish(m)
        self.assertIsNone(result['classification'])
        self.assertEqual(m.snapshot()['classifications'], [])
        self.assertEqual([r['ref']['kind'] for r in result['records']], ['skill-request', 'skill', 'skill-revision'])
        package = m.resolve(b.subject, 'skill-revision')
        self.assertEqual(package['manifest']['contents'][0]['content_length'], len(b'Outer package claims declarative_only'))
        self.assertEqual(package['manifest_digest'], c.digest(package['manifest']))
        self.assertEqual(package['classifier_input'], b.classifier)

    def test_declarative_closed_content(self):
        b, m = ready(True)
        result = m.consume(b.envelope('consume'))
        self.assertEqual(result['outcome'], 'declarative_only')
        self.assertTrue(result['classification_input_conformant'])
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))
        self.assertEqual(len(m.resolve(b.subject, 'skill-revision')['manifest']['contents']), 2)

    def test_nested_executable(self):
        for behavior in ('script', 'code', 'binary', 'command', 'installer', 'macro', 'active_template', 'resource_triggered'):
            b, m = ready(True, {'embedded': behavior}, False)
            self.outcome(b, m, 'executable_bearing')
            self.assertEqual(m.consume(b.envelope('consume'))['outcome'], 'executable_bearing')

    def test_dynamic_and_unknown_behavior(self):
        for behavior in ('dynamic_load', 'dynamic_download', 'unknown'):
            b, m = ready(True, {'embedded': behavior}, False)
            decision = self.outcome(b, m, 'unresolved')
            self.assertIn('behavior-unresolved', decision['reasons'])

    def test_unknown_dominates_executable(self):
        b, m = ready(True, {'embedded': 'script', 'root': 'unknown'}, False)
        self.outcome(b, m, 'unresolved')

    def test_metadata_cannot_prove_declarative(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.publish(m, name='safe-declarative-skill')
        self.outcome(b, m, 'unresolved')
        for kind in ('Importer', 'Provider', 'manifest', 'historical-execution'):
            e = b.envelope('classify')
            e['request']['issuer'] = kind
            self.reject(m, b.sign(e), 'schema')
        b.observe({'root': 'script'})
        self.outcome(b, m, 'executable_bearing')

    def test_mime_and_entry_name_cannot_hide_code(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.root = b.content('claimed-markdown', b'executable', media_claim='text/markdown')
        b.entries, b.closure = [dict(name='README.md', content=b.root)], [b.root]
        b.publish(m)
        b.observe({'claimed-markdown': 'code'})
        self.outcome(b, m, 'executable_bearing')

    def test_missing_dependency_unresolved(self):
        b, m = ready(True, classify=False)
        child = next(r for r in b.closure if r['id'] == 'embedded')
        b.records = [r for r in b.records if r['ref'] != child]
        b.current = [r for r in b.current if r != child]
        decision = self.outcome(b, m, 'unresolved')
        self.assertIn('content-unresolved', decision['reasons'])

    def test_missing_creation_dependency_refuses_revision(self):
        b, m = Builder(True), v.Model(schemas=SCHEMAS)
        child = next(r for r in b.closure if r['id'] == 'embedded')
        b.records = [r for r in b.records if r['ref'] != child]
        b.current = [r for r in b.current if r != child]
        self.reject(m, b.envelope(), 'unresolved-reference')

    def test_outside_or_mutable_dependency_unresolved(self):
        b, m = ready(classify=False)
        b.observe(observed_references=[ext('content', 'not-in-closed-set')])
        decision = self.outcome(b, m, 'unresolved')
        self.assertIn('reference-coverage', decision['reasons'])
        e = b.envelope('classify')
        row = next(r for r in e['database']['records'] if r['ref'] == b.evidence[0])
        row['payload']['observed_references'] = [ext('mutable-url')]
        replacement = c.record('observation', row['ref']['id'], row['payload'])
        row.update(replacement)
        self.reject(m, b.sign(e), 'schema')

    def test_partial_masquerading_and_conflicting_coverage(self):
        for fields in (dict(coverage='partial'), dict(coverage='unknown'), dict(status='masquerading'),
                       dict(status='unknown'), dict(status='conflicting')):
            b, m = ready(classify=False)
            b.observe(**fields)
            self.outcome(b, m, 'unresolved')

    def test_missing_one_node_coverage(self):
        b, m = ready(True, classify=False)
        removed = b.evidence.pop()
        b.current.remove(removed)
        self.outcome(b, m, 'unresolved')

    def test_conflicting_current_observations(self):
        b, m = ready(classify=False)
        body = b.body(b.evidence[0])
        body.update(behavior='script', attestation=ext('classifier-attestation', 'other'))
        b.add('observation', 'conflicting', body)
        decision = self.outcome(b, m, 'unresolved')
        self.assertIn('coverage-ambiguous-or-missing', decision['reasons'])

    def test_extra_observation_outside_closure(self):
        b, m = ready(classify=False)
        body = b.body(b.evidence[0])
        body.update(subject=ext('content', 'outside'), attestation=ext('classifier-attestation', 'other'))
        b.add('observation', 'outside', body)
        self.outcome(b, m, 'unresolved')

    def test_selected_evidence_exact_and_ordered(self):
        b, m = ready(True, classify=False)
        self.outcome(b, m, 'unresolved', evidence=list(reversed(b.evidence)))
        self.outcome(b, m, 'unresolved', evidence=[])

    def test_evidence_must_match_exact_content_and_classifier(self):
        for fields in (dict(content_digest=c.digest('other')), dict(content_length=0), dict(scope=scope('two')),
                       dict(purpose='different purpose'), dict(engine=ext('protected-classifier', 'other')),
                       dict(representation='other representation')):
            b, m = ready(classify=False)
            b.observe(**fields)
            self.outcome(b, m, 'unresolved')

    def test_attestation_cannot_cover_two_payloads(self):
        b, m = ready(True, classify=False)
        b.observe(attestation=ext('classifier-attestation', 'reused'))
        decision = self.outcome(b, m, 'unresolved')
        self.assertIn('attestation-reused', decision['reasons'])

    def test_retired_attestation_reuse_is_unresolved(self):
        b, m = ready(classify=False)
        prior = b.body(b.evidence[0])['attestation']
        b.observe({'root': 'script'}, attestation=prior)
        decision = self.outcome(b, m, 'unresolved')
        self.assertIn('attestation-reused', decision['reasons'])
        self.assertEqual(m.consume(b.envelope('consume'))['outcome'], 'unresolved')

    def test_classifier_drift_requires_new_decision(self):
        b, m = ready()
        old = b.classification
        b.advance_classifier()
        self.reject(m, b.envelope('consume'), 'classification-input-drift', True)
        self.outcome(b, m, 'unresolved')
        b.observe()
        self.outcome(b, m, 'declarative_only')
        self.assertEqual(m.resolve(old, 'skill-classification')['outcome'], 'declarative_only')
        self.assertNotEqual(b.classification, old)

    def test_unknown_stale_classifier(self):
        b, m = ready(classify=False)
        old = b.advance_classifier()
        self.outcome(b, m, 'unresolved', classifier=old)
        self.outcome(b, m, 'unresolved', classifier=ext('classifier', 'unknown'))

    def test_newer_provided_classifier_blocks_old_current(self):
        b, m = ready(classify=False)
        old = b.advance_classifier()
        b.current = [r for r in b.current if c.slot(r) != c.slot(old)] + [old]
        b.classifier = old
        self.outcome(b, m, 'unresolved')

    def test_newer_provided_content_blocks_old_current(self):
        b, m = ready(classify=False)
        b.content('root', b'new content', revision='2')
        b.current = [r for r in b.current if c.slot(r) != c.slot(b.root)] + [b.root]
        self.outcome(b, m, 'unresolved')

    def test_newer_provided_observation_blocks_old_current(self):
        b, m = ready(classify=False)
        old = b.evidence[0]
        body = b.body(old)
        body.update(behavior='script', attestation=ext('classifier-attestation', 'successor'))
        b.add('observation', old['id'], body, '2')
        b.current = [r for r in b.current if c.slot(r) != c.slot(old)] + [old]
        self.outcome(b, m, 'unresolved')

    def omitted_newer_revision(self, kind):
        b, m = ready(classify=False)
        old = {'classifier': b.classifier, 'content': b.root, 'observation': b.evidence[0]}[kind]
        body = b.body(old)
        if kind == 'classifier':
            body['rules'] = ext('classification-rules', 'new')
        elif kind == 'content':
            raw = b'updated content'
            body.update(content_hex=raw.hex(), content_length=len(raw), content_digest='sha256:' + hashlib.sha256(raw).hexdigest())
        else:
            body.update(behavior='script', attestation=ext('classifier-attestation', 'new'))
        higher = b.add(kind, old['id'], body, '2')
        row = next(r for r in b.records if r['ref'] == higher)
        b.current = [r for r in b.current if c.slot(r) != c.slot(old)] + [old]
        self.outcome(b, m, 'unresolved')
        restored = v.Model(m.history(), SCHEMAS)
        b.records.remove(row)
        event = b.envelope('classify')
        result = m.apply(event)
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(restored.apply(event), result)
        self.assertEqual(restored.snapshot(), m.snapshot())
        b.classification = result['classification']
        self.assertEqual(m.consume(b.envelope('consume'))['outcome'], 'unresolved')
        # Recovery requires the actual higher current input, not its omission.
        b.records.append(row)
        b.current = [r for r in b.current if c.slot(r) != c.slot(old)] + [higher]
        if kind == 'classifier':
            b.classifier = higher
            b.observe()
        elif kind == 'content':
            b.root, b.closure = higher, [higher]
            b.entries = [dict(name='SKILL.md', content=higher)]
            b.publish(m)
            b.observe()
        else:
            b.evidence = [higher]
        expected_outcome = 'executable_bearing' if kind == 'observation' else 'declarative_only'
        self.outcome(b, m, expected_outcome)
        self.assertEqual(m.consume(b.envelope('consume'))['outcome'], expected_outcome)

    def test_omitted_newer_classifier_stays_unresolved_after_restart(self):
        self.omitted_newer_revision('classifier')

    def test_omitted_newer_content_stays_unresolved_after_restart(self):
        self.omitted_newer_revision('content')

    def test_omitted_newer_observation_stays_unresolved_after_restart(self):
        self.omitted_newer_revision('observation')

    def test_content_update_needs_new_package_and_coverage(self):
        b, m = ready()
        old_subject, old_decision = b.subject, b.classification
        b.root = b.content('root', b'new content', revision='2')
        self.reject(m, b.envelope('consume'), 'classification-input-drift', True)
        self.outcome(b, m, 'unresolved')
        b.entries, b.closure = [dict(name='SKILL.md', content=b.root)], [b.root]
        b.publish(m)
        self.assertEqual(m.resolve(b.subject, 'skill-revision')['previous'], old_subject)
        self.outcome(b, m, 'unresolved')
        b.observe()
        self.outcome(b, m, 'declarative_only')
        self.reject(m, b.envelope('consume', subject=old_subject, classification=old_decision), 'skill-not-current', True)

    def test_equal_bytes_distinct_identities(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        first = b.publish(m, name='one')['revision']
        b.subject = None
        second = b.publish(m, name='two')['revision']
        self.assertEqual(m.resolve(first, 'skill-revision')['manifest_digest'], m.resolve(second, 'skill-revision')['manifest_digest'])
        self.assertNotEqual(first['id'], second['id'])
        b.observe()
        self.outcome(b, m, 'declarative_only')
        self.outcome(b, m, 'unresolved', subject=first, expected=None)

    def test_byte_digest_length_integrity(self):
        for fields in (dict(content_digest=c.digest('wrong')), dict(content_length=1)):
            b, m = Builder(), v.Model(schemas=SCHEMAS)
            b.root = b.content('bad-bytes', **fields)
            b.entries, b.closure = [dict(name='file', content=b.root)], [b.root]
            self.reject(m, b.envelope(), 'content-bytes')

    def test_closure_exact_not_extra_missing_or_duplicate(self):
        b, m = Builder(True), v.Model(schemas=SCHEMAS)
        self.reject(m, b.envelope(closure=[b.root]), 'content-closure')
        other = b.content('unused')
        self.reject(m, b.envelope(closure=v.ordered(b.closure + [other])), 'content-closure')
        self.reject(m, b.envelope(closure=v.ordered(b.closure + [b.root])), 'closure-order')

    def test_entry_names_and_order(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        for name in ('../file', '/file', 'a//file', 'a\\file', './file'):
            self.reject(m, b.envelope(entries=[dict(name=name, content=b.root)]), 'entry-name')
        self.reject(m, b.envelope(entries=[dict(name='z', content=b.root), dict(name='a', content=b.root)]), 'entry-order')
        self.reject(m, b.envelope(entries=b.entries * 2), 'entry-order')

    def test_cross_scope_and_actor(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        self.reject(m, b.envelope(actor=actor('two')), 'actor-lineage')
        other = b.content('other-tenant', scope=scope('two'))
        self.reject(m, b.envelope(entries=[dict(name='file', content=other)], closure=[other]), 'content-scope')
        b.lineage['authenticated_actors'] = []
        self.reject(m, b.envelope(), 'authentication-unresolved')

    def test_creation_requires_exact_governed_classifier(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        self.reject(m, b.envelope(classifier=ext('classifier', 'missing')), 'unresolved-reference')
        self.reject(m, b.envelope(purpose='other purpose'), 'classifier-boundary')

    def test_expected_heads_and_negative_successor(self):
        b, m = ready()
        old = b.classification
        self.reject(m, b.envelope(expected=None), 'skill-expected-current')
        self.reject(m, b.envelope('classify', expected=None), 'classification-expected-current')
        b.observe({'root': 'unknown'})
        self.outcome(b, m, 'unresolved')
        self.assertEqual(m.resolve(b.classification, 'skill-classification')['previous'], old)
        self.reject(m, b.envelope('consume', classification=old), 'classification-not-current', True)

    def test_same_key_exact_replay(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        result = m.apply(e)
        self.assertEqual(result, m.apply(copy.deepcopy(e)))
        self.assertEqual(len(m.history()), 1)

    def test_same_key_changed_payload_conflicts(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        m.apply(e)
        for fields in (dict(name='other'), dict(entries=[dict(name='renamed', content=b.root)]), dict(classifier=ext('classifier', 'other'))):
            changed = copy.deepcopy(e)
            changed['request'].update(fields)
            self.reject(m, b.sign(changed), 'idempotency-conflict')

    def test_old_positive_replay_is_not_new_use(self):
        b, m = ready()
        old = m.history()[-1]
        old_decision = b.classification
        b.observe({'root': 'unknown'})
        self.outcome(b, m, 'unresolved')
        before = m.snapshot()
        self.assertEqual(m.apply(old)['classification'], old_decision)
        self.assertEqual(m.snapshot(), before)
        self.reject(m, b.envelope('consume', classification=old_decision), 'classification-not-current', True)

    def test_observed_classifier_head_cannot_roll_back(self):
        b, m = ready()
        old = b.envelope('consume')
        b.advance_classifier()
        b.observe()
        b.publish(m, name='second-skill', expected=None)
        self.reject(m, old, 'classification-reassessment', True)

    def test_reference_rebind_is_atomic(self):
        b, m = ready()
        e = b.envelope('classify')
        row = next(r for r in e['database']['records'] if r['ref'] == b.classifier)
        row['payload']['representation'] = 'changed'
        replacement = c.record('classifier', row['ref']['id'], row['payload'])
        row.update(replacement)
        e['database']['current'] = [replacement['ref'] if r == b.classifier else r for r in e['database']['current']]
        e['request']['classifier'] = replacement['ref']
        self.reject(m, b.sign(e), 'reference-rebind')

    def test_no_lifecycle_operations(self):
        b, m = ready()
        for action in ('install', 'activate', 'resolve', 'dispatch', 'execute', 'admit', 'qualify', 'production-use'):
            e = b.envelope('consume')
            e['request']['operation'] = action
            self.reject(m, b.sign(e), 'schema', True)
        e = b.envelope('consume')
        e['request']['safety_pass'] = True
        self.reject(m, b.sign(e), 'schema', True)

    def test_recovery(self):
        b, m = ready(True)
        restored = v.Model(m.history(), SCHEMAS)
        self.assertEqual(restored.snapshot(), m.snapshot())
        self.assertEqual(restored.consume(b.envelope('consume'))['outcome'], 'declarative_only')
        for history in (list(reversed(m.history())), m.history() + [m.history()[0]]):
            with self.assertRaises(v.Rejection):
                v.Model(history, SCHEMAS)

    def test_detached_outputs_and_inputs(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        result = m.apply(e)
        before = m.snapshot()
        result['records'][0]['payload']['request']['name'] = 'changed'
        e['request']['name'] = 'changed'
        history = m.history()
        history[0]['request']['name'] = 'changed'
        self.assertEqual(m.snapshot(), before)
        self.assertEqual(m.history()[0]['request']['name'], 'skill')

    def test_request_and_input_digests(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        e['payload_digest'] = c.digest('bad')
        self.reject(m, e, 'payload-digest')
        e = b.envelope()
        e['request']['input_cut'] = c.digest('bad')
        self.reject(m, e, 'input-cut')

    def test_canonical_and_implicit_names(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        for name in ('*', 'latest', 'current', 'e\u0301'):
            self.reject(m, b.envelope(name=name))
        refs = [m.apply(b.envelope(name=x))['revision'] for x in ('skill', ' skill ', 'Skill')]
        self.assertEqual(len({r['id'] for r in refs}), 3)

    def test_empty_bytes_and_entry_aliases(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        b.root = b.content('empty', b'')
        b.closure = [b.root]
        b.entries = [dict(name='a', content=b.root), dict(name='b', content=b.root)]
        b.publish(m)
        b.observe()
        self.outcome(b, m, 'declarative_only')
        value = m.resolve(b.subject, 'skill-revision')['manifest']
        self.assertEqual(value['total_length'], 0)
        self.assertEqual(len(value['contents']), 1)

    def test_closed_shape_and_resource_limits(self):
        b, m = Builder(), v.Model(schemas=SCHEMAS)
        e = b.envelope()
        e['request']['importer'] = 'trusted'
        self.reject(m, e, 'schema')
        e = b.envelope()
        e['database']['records'] *= 129
        self.reject(m, e, 'record-count')
        for i in range(35):
            b.content('large-' + str(i), b'x' * 8192)
        self.reject(m, b.envelope(), 'envelope-size')
        with self.assertRaises(v.Rejection):
            v.Model([{}] * 33, SCHEMAS)
        with self.assertRaises(v.Rejection):
            v.Model([{}], SCHEMAS)


if __name__ == '__main__':
    unittest.main()
