"""Finite protected classification and handling inputs, never live data access."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_data_handling as v

c = v.c
sys.modules['validate_authorization'] = v.a
t = v.launcher.load_checked('_ct22_fixture_authorization', v.ROOT.parent / 'authorization_v1/tests/test_authorization_contract.py',
    '253f69e0e58708ec0932a6e0cf3ef19ae011fc88cc8aba1babdbb1cd897b53f0')
SCHEMAS = v.Schemas()
CLASS_INTERNAL = ['data.class', 'fixture.owner', 'internal']
CLASS_PRIVATE = ['data.class', 'fixture.owner', 'private']


class Builder:
    def __init__(self):
        self.b, upstream = t.ready(authorize=False)
        self.source, self.bootstrap = self.b.source.history(), upstream.history()
        self.m = v.Model(self.source, self.bootstrap, schemas=SCHEMAS)
        self.records, self.current, self.sequence = [], [], 0
        self.now = 10
        self.subjects, self.policies, self.evidences, self.classifications = [], {}, {}, {}
        self.handling = self.authorization = None
        base = dict(scope=self.b.scope, actor=self.b.actor, valid_from=0, expires_at=100)
        self.registry = self.add('data-registry', 'registry', dict(base, issuer='BP03R2-Classification',
            state='accepted', owners=['fixture.owner'], entries=v.ordered([
                dict(class_ref=CLASS_INTERNAL, representations=['text']),
                dict(class_ref=CLASS_PRIVATE, representations=['text'])]), retired=[]))
        self.classifier, self.classifier_authority = t.ext('classifier'), t.ext('classifier-authority')
        self.add_subject('one')
        op = self.b.body(self.b.op)
        self.context = self.add('handling-context', 'context', dict(base, issuer='protected-content',
            subject=self.b.op, state='active', action=op['action'], purpose=op['purpose'],
            source_cut=op['source_cut'], target=op['target'], payload_digest=op['payload_digest'],
            destination=t.ext('destination'), environment=t.ext('environment'),
            representation='text', sources=v.ordered(self.subjects)))
        self.handling_policy = self.add('handling-policy', 'handling-policy', dict(base,
            issuer='BP03R2-Handling', subject=self.b.op, context=self.context,
            effect='allow', order='jcs-v1'))

    def add(self, kind, name, payload):
        revision = str(1 + max([int(r['ref']['revision']) for r in self.records
            if c.slot(r['ref']) == (kind, name)] or [0]))
        row = c.record(kind, name, payload, revision)
        self.records.append(row)
        self.current = [x for x in self.current if c.slot(x) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref):
        return copy.deepcopy(next(row['payload'] for row in self.records if row['ref'] == ref))

    def advance(self, ref, **changes):
        return self.add(ref['kind'], ref['id'], dict(self.body(ref), **changes))

    def add_subject(self, name, classes=None, coverage=None):
        classes = copy.deepcopy(classes if classes is not None else [CLASS_INTERNAL])
        coverage = copy.deepcopy(coverage if coverage is not None else ['body'])
        base = dict(scope=self.b.scope, actor=self.b.actor, valid_from=0, expires_at=100)
        subject = self.add('data-subject', 'source-' + name, dict(base, issuer='protected-content',
            source_cut=t.ext('source-cut'), representation='text',
            provenance=[t.ext('protected-provenance', name)], content_digest=c.digest('same-content')))
        evidence = self.add('classification-evidence', 'evidence-' + name, dict(base,
            issuer='protected-classifier', authority=self.classifier_authority, subject=subject,
            source_cut=t.ext('source-cut'), representation='text',
            provenance=self.body(subject)['provenance'], classifier=self.classifier,
            registry=self.registry, state='complete', coverage=coverage, classes=v.ordered(classes)))
        outputs = v.ordered(classes)
        policy = self.add('classifier-policy', 'policy-' + name, dict(base, issuer='BP03R2-Classification',
            subject=subject, registry=self.registry, classifier=self.classifier,
            evidence_issuer='protected-classifier', evidence_authority=self.classifier_authority,
            evidence=[evidence], coverage=coverage, output_sets=[outputs], order='jcs-v1', state='active'))
        self.subjects.append(subject); self.policies[c.key(subject)] = policy
        self.evidences[c.key(subject)] = [evidence]
        return subject

    def add_source(self, name):
        subject = self.add_subject(name)
        self.context = self.advance(self.context, sources=v.ordered(self.subjects))
        self.handling_policy = self.advance(self.handling_policy, context=self.context)
        return subject

    def add_evidence(self, subject, name, classes, coverage):
        policy_ref = self.policies[c.key(subject)]
        source = self.body(subject); policy = self.body(policy_ref)
        base = dict(scope=self.b.scope, actor=self.b.actor, valid_from=0, expires_at=100)
        evidence = self.add('classification-evidence', 'evidence-' + name, dict(base,
            issuer='protected-classifier', authority=self.classifier_authority, subject=subject,
            source_cut=source['source_cut'], representation=source['representation'],
            provenance=source['provenance'], classifier=self.classifier, registry=self.registry,
            state='complete', coverage=coverage, classes=v.ordered(classes)))
        evidences = v.ordered(self.evidences[c.key(subject)] + [evidence])
        all_classes = v.ordered(list({tuple(x): x for ref in evidences
            for x in self.body(ref)['classes']}.values()))
        all_coverage = sorted(set(policy['coverage']) | set(coverage))
        self.policies[c.key(subject)] = self.advance(policy_ref, evidence=evidences,
            coverage=all_coverage, output_sets=[all_classes])
        self.evidences[c.key(subject)] = evidences
        return evidence

    def db(self):
        return copy.deepcopy(dict(records=self.records, current=self.current, authorization=self.b.db()))

    def sign(self, e):
        e = copy.deepcopy(e)
        e['request']['source_base'] = self.m._base
        e['request']['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(e['request'])
        return e

    def envelope(self, op='classify', subject=None, **fields):
        self.sequence += 1; subject = subject or (self.subjects[0] if op == 'classify' else self.b.op)
        issuer = {'classify':'BP03R2-Classification', 'handle':'BP03R2-Handling',
                  'authorize':'BP03', 'consume':'BP04'}[op]
        q = dict(operation=op, issuer=issuer, idempotency='ct22-request-' + str(self.sequence),
                 scope=self.b.scope, actor=self.b.actor, now=self.now)
        if op == 'classify':
            policy = self.policies[c.key(subject)]
            q.update(subject=subject, policy=policy, evidence=self.evidences[c.key(subject)],
                outputs=self.body(self.evidences[c.key(subject)][0])['classes'],
                coverage=self.body(policy)['coverage'], expected=self.m._classifications.get(c.slot(subject)))
        elif op == 'handle':
            q.update(subject=self.b.op, context=self.context, policy=self.handling_policy,
                classifications=v.ordered([dict(decision=ref, outputs=self.m.resolve(ref, 'data-classification-decision')['outputs'])
                    for ref in self.classifications.values()]),
                expected=self.m._handling.get(c.slot(self.b.op)))
            q.update(fields); fields = {}
            base = dict(scope=self.b.scope, actor=self.b.actor, valid_from=0, expires_at=100)
            predicates = []
            for role, pred_issuer in v.ROLES:
                predicates.append(self.add('data-predicate', role, dict(base, issuer=pred_issuer,
                    role=role, subject=self.b.op, context=q['context'],
                    classifications=q['classifications'], outcome='satisfied')))
            q.setdefault('predicates', predicates)
        else:
            inner_fields = fields.pop('authorization_fields', {})
            self.b.now = self.now
            inner = self.b.envelope(op, **inner_fields)
            q.update(subject=self.b.op, context=self.context, handling=self.handling,
                     authorization_request=inner['request'])
        q.update(fields)
        return self.sign(dict(database=self.db(), request=q))

    def apply(self, op='classify', subject=None, **fields):
        e = self.envelope(op, subject, **fields)
        result = self.m.apply(e)
        if op == 'classify': self.classifications[c.key(e['request']['subject'])] = result['decision']
        elif op == 'handle': self.handling = result['decision']
        elif op == 'authorize':
            self.authorization = result['authorization']; self.b.decision = result['authorization']
        return result


def ready(stage='handled'):
    b = Builder()
    if stage == 'empty': return b
    b.apply('classify')
    if stage == 'classified': return b
    b.apply('handle')
    if stage == 'handled': return b
    b.apply('authorize')
    if stage == 'authorized': return b
    b.apply('consume')
    return b


class DataHandlingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, b, envelope, code=None):
        before = (b.m.snapshot(), b.m.history(), copy.deepcopy(b.m._observed),
                  copy.deepcopy(b.m._bindings), copy.deepcopy(b.m._replays))
        with self.assertRaises(v.Rejection) as caught: b.m.apply(envelope)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertEqual((b.m.snapshot(), b.m.history(), b.m._observed,
                          b.m._bindings, b.m._replays), before)

    def unresolved(self, b, op, reason=None, **fields):
        result = b.apply(op, **fields)
        self.assertEqual(result['outcome'], 'unresolved')
        if reason: self.assertEqual(b.m.resolve(result['decision'],
            'data-classification-decision' if op == 'classify' else 'data-handling-decision')['reason'], reason)
        if op == 'classify': self.assertEqual(result['outputs'], [])
        return result

    def test_full_chain_smoke(self):
        b = ready('consumed')
        self.assertEqual(b.m.resolve(b.handling, 'data-handling-decision')['outcome'], 'allowed')
        self.assertEqual(b.m._auth.resolve(b.authorization, ('authorization-decision',))['outcome'], 'authorized')
        self.assertIn(c.key(b.authorization), b.m._adapters)
        for key in ('operation_authorized', 'dispatch', 'data_access', 'privacy', 'export'):
            self.assertFalse(b.m._replays[('BP04', 'ct22-request-4')][1][key])

    def test_two_sources_same_bytes_remain_distinct(self):
        b = Builder(); second = b.add_source('two')
        self.assertEqual(b.body(b.subjects[0])['content_digest'], b.body(second)['content_digest'])
        first = b.apply('classify', subject=b.subjects[0])
        later = b.apply('classify', subject=second)
        self.assertNotEqual(first['decision'], later['decision'])
        handled = b.apply('handle')
        self.assertEqual(handled['outcome'], 'allowed')
        bound = b.m.resolve(handled['decision'], 'data-handling-decision')['request']['classifications']
        self.assertEqual(bound, v.ordered([dict(decision=first['decision'], outputs=first['outputs']),
                                           dict(decision=later['decision'], outputs=later['outputs'])]))

    def test_multiple_evidence_and_outputs_use_canonical_total_order(self):
        b = Builder(); subject = b.subjects[0]
        b.add_evidence(subject, 'metadata', [CLASS_PRIVATE], ['metadata'])
        outputs = v.ordered([CLASS_INTERNAL, CLASS_PRIVATE])
        result = b.apply('classify', outputs=outputs, coverage=['body','metadata'])
        self.assertEqual((result['outcome'], result['outputs']), ('classified', outputs))
        self.assertEqual(b.apply('handle')['outcome'], 'allowed')

    def test_malformed_evidence_sequences_preserve_positive_head(self):
        for change in ('duplicate', 'reordered', 'duplicate-output', 'reordered-output', 'missing-evidence'):
            with self.subTest(change=change):
                b = Builder(); subject = b.subjects[0]
                b.add_evidence(subject, 'metadata', [CLASS_PRIVATE], ['metadata'])
                outputs = v.ordered([CLASS_INTERNAL, CLASS_PRIVATE])
                positive = b.apply('classify', outputs=outputs, coverage=['body','metadata'])
                current = b.m._classifications[c.slot(subject)]
                fields = dict(outputs=outputs, coverage=['body','metadata'])
                evidence = b.evidences[c.key(subject)]
                if change == 'duplicate': fields['evidence'] = evidence + evidence[:1]
                if change == 'reordered': fields['evidence'] = list(reversed(evidence))
                if change == 'duplicate-output': fields['outputs'] = outputs + outputs[:1]
                if change == 'reordered-output': fields['outputs'] = list(reversed(outputs))
                if change == 'missing-evidence': fields['evidence'] = evidence[:1]
                self.reject(b, b.envelope('classify', **fields))
                self.assertEqual(b.m._classifications[c.slot(subject)], current)
                self.assertEqual(b.m.resolve(positive['decision'], 'data-classification-decision')['outcome'], 'classified')

    def test_evidence_binding_mismatch_is_rejected_not_new_head(self):
        alterations = dict(issuer='foreign-classifier', source_cut=t.ext('source-cut','other'),
            representation='bytes', provenance=[t.ext('protected-provenance','other')],
            classifier=t.ext('classifier','other'), registry=t.ext('data-registry','other'))
        for field, value in alterations.items():
            with self.subTest(field=field):
                b = Builder(); first = b.apply('classify'); subject = b.subjects[0]
                old = b.evidences[c.key(subject)][0]
                newer = b.advance(old, **{field:value})
                b.evidences[c.key(subject)] = [newer]
                policy = b.policies[c.key(subject)]
                b.policies[c.key(subject)] = b.advance(policy, evidence=[newer])
                self.reject(b, b.envelope('classify'))
                self.assertEqual(b.m._classifications[c.slot(subject)], first['decision'])

    def test_incomplete_evidence_signs_empty_unresolved(self):
        for state in ('partial','conflicting','unknown'):
            with self.subTest(state=state):
                b = Builder(); subject = b.subjects[0]
                old = b.evidences[c.key(subject)][0]
                newer = b.advance(old, state=state)
                b.evidences[c.key(subject)] = [newer]
                policy = b.policies[c.key(subject)]
                b.policies[c.key(subject)] = b.advance(policy, evidence=[newer])
                self.unresolved(b, 'classify', 'evidence-incomplete')

    def test_registry_and_mapping_unknowns_are_unresolved(self):
        b = Builder(); b.registry = b.advance(b.registry, state='revoked')
        subject = b.subjects[0]
        ev = b.advance(b.evidences[c.key(subject)][0], registry=b.registry)
        b.evidences[c.key(subject)] = [ev]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], registry=b.registry, evidence=[ev])
        self.unresolved(b, 'classify', 'registry-not-accepted')
        b = Builder(); subject = b.subjects[0]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], output_sets=[])
        self.unresolved(b, 'classify', 'unmapped-class-combination')

    def test_unknown_class_and_coverage_gap_are_unresolved(self):
        b = Builder(); subject = b.subjects[0]
        unknown = ['data.class','fixture.owner','unknown']
        ev = b.advance(b.evidences[c.key(subject)][0], classes=[unknown])
        b.evidences[c.key(subject)] = [ev]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], evidence=[ev], output_sets=[[unknown]])
        self.unresolved(b, 'classify', 'unknown-or-inapplicable-class', outputs=[unknown])
        b = Builder(); subject = b.subjects[0]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], coverage=['body','metadata'])
        self.unresolved(b, 'classify', 'evidence-coverage-incomplete')

    def test_classification_negative_successor_and_cas(self):
        b = ready('classified'); subject = b.subjects[0]
        positive = b.classifications[c.key(subject)]
        old_ev = b.evidences[c.key(subject)][0]
        newer = b.advance(old_ev, state='partial')
        b.evidences[c.key(subject)] = [newer]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], evidence=[newer])
        negative = self.unresolved(b, 'classify', 'evidence-incomplete')
        self.assertEqual(b.m.resolve(negative['decision'], 'data-classification-decision')['previous'], positive)
        self.reject(b, b.envelope('classify', expected=positive), 'decision-expected-current')
        newest = b.advance(newer, state='complete')
        b.evidences[c.key(subject)] = [newest]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], evidence=[newest])
        recovered = b.apply('classify')
        self.assertEqual(recovered['outcome'], 'classified')
        self.assertEqual(b.m.resolve(recovered['decision'], 'data-classification-decision')['previous'], negative['decision'])

    def test_classification_highwater_omission_survives_recovery(self):
        b = ready('classified'); subject = b.subjects[0]
        old = b.evidences[c.key(subject)][0]
        high = b.advance(old, state='partial')
        b.evidences[c.key(subject)] = [high]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], evidence=[high])
        self.unresolved(b, 'classify', 'evidence-incomplete')
        b.m = v.Model(b.source, b.bootstrap, b.m.history(), schemas=SCHEMAS)
        b.records = [row for row in b.records if row['ref'] != high]
        b.current = [old if ref == high else ref for ref in b.current]
        b.evidences[c.key(subject)] = [old]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], evidence=[old])
        self.reject(b, b.envelope('classify'), 'observed-rollback')

    def test_equal_digest_across_lineage_does_not_merge_scope(self):
        b = Builder(); first = b.subjects[0]
        base = b.body(first)
        other = b.add('data-subject', 'other-lineage', dict(base,
            scope=t.scope('two'), actor=t.actor('two')))
        self.assertEqual(b.body(other)['content_digest'], base['content_digest'])
        bad = b.envelope('classify', subject=first)
        bad['request']['subject'] = other
        bad = b.sign(bad)
        self.reject(b, bad)

    def test_handling_requires_complete_decision_sequence(self):
        b = Builder(); b.add_source('two')
        b.apply('classify', subject=b.subjects[0]); b.apply('classify', subject=b.subjects[1])
        complete = b.envelope('handle')
        first = complete['request']['classifications'][0]
        for entries in ([], [first], [first, first], list(reversed(complete['request']['classifications']))):
            with self.subTest(entries=entries):
                self.unresolved(b, 'handle', classifications=entries)
        self.assertEqual(b.apply('handle')['outcome'], 'allowed')

    def test_bare_label_is_not_handling_decision(self):
        b = ready('classified')
        bad = b.envelope('handle', classifications=[dict(decision=CLASS_INTERNAL, outputs=[CLASS_INTERNAL])])
        self.reject(b, bad, 'schema')
        b = ready('classified')
        self.unresolved(b, 'handle', classifications=[])

    def test_stale_classification_and_output_drift_block_handling(self):
        b = ready('classified'); subject = b.subjects[0]
        old = b.classifications[c.key(subject)]
        b.apply('classify')
        old_entry = [dict(decision=old, outputs=[CLASS_INTERNAL])]
        self.unresolved(b, 'handle', classifications=old_entry)
        b = ready('classified')
        ref = b.classifications[c.key(b.subjects[0])]
        self.unresolved(b, 'handle', classifications=[dict(decision=ref, outputs=[CLASS_PRIVATE])])

    def test_predicate_sequence_must_match_exact_classifications(self):
        for role in ('privacy','lifecycle','export','safety'):
            with self.subTest(role=role):
                b = ready('classified'); envelope = b.envelope('handle')
                index = [x[0] for x in v.ROLES].index(role)
                old = envelope['request']['predicates'][index]
                wrong = b.advance(old, classifications=[])
                envelope['request']['predicates'][index] = wrong
                envelope['database'] = b.db(); envelope = b.sign(envelope)
                result = b.m.apply(envelope)
                self.assertEqual(result['outcome'], 'unresolved')
                self.assertIsNone(b.m._adapters.get(c.key(result['decision'])))

    def test_handling_policy_and_predicate_three_states(self):
        for change, value, expected in (('policy','deny','denied'), ('policy','unknown','unresolved'),
                                         ('privacy','denied','denied'), ('export','unresolved','unresolved')):
            with self.subTest(change=change, value=value):
                b = ready('classified')
                if change == 'policy': b.handling_policy = b.advance(b.handling_policy, effect=value)
                else:
                    envelope = b.envelope('handle')
                    index = [x[0] for x in v.ROLES].index(change)
                    old = envelope['request']['predicates'][index]
                    envelope['request']['predicates'][index] = b.advance(old, outcome=value)
                    envelope['database'] = b.db(); envelope = b.sign(envelope)
                    result = b.m.apply(envelope)
                    self.assertEqual(result['outcome'], expected)
                    continue
                self.assertEqual(b.apply('handle')['outcome'], expected)

    def test_negative_handling_head_blocks_old_positive(self):
        b = ready('handled'); positive = b.handling
        b.handling_policy = b.advance(b.handling_policy, effect='deny')
        denied = b.apply('handle')
        self.assertEqual(denied['outcome'], 'denied')
        self.assertEqual(b.m.resolve(denied['decision'], 'data-handling-decision')['previous'], positive)
        self.reject(b, b.envelope('authorize', handling=positive), 'handling-not-current-allowed')
        self.reject(b, b.envelope('handle', expected=positive), 'decision-expected-current')

    def test_final_authorization_requires_real_current_handling(self):
        b = ready('classified')
        self.reject(b, b.envelope('authorize', handling=t.ext('data-handling-decision', 'bare')))
        b = ready('handled'); result = b.apply('authorize')
        self.assertEqual(result['outcome'], 'authorized')
        binding = b.m.resolve(result['binding'], 'handling-authorization-binding')
        self.assertEqual((binding['handling'], binding['authorization'], binding['predicate']),
                         (b.handling, b.authorization,
                          b.m._auth.resolve(b.authorization, ('authorization-decision',))['predicates'][1]))

    def test_ct15_can_still_narrow_allowed_handling(self):
        b = ready('handled')
        result = b.apply('authorize', authorization_fields={'policy_changes': {'effect':'deny'}})
        self.assertEqual(result['outcome'], 'denied')
        self.reject(b, b.envelope('consume'), 'authorization-not-current-positive')

    def test_action_boundary_rechecks_handling_and_authorization(self):
        b = ready('authorized'); consumed = b.apply('consume')
        self.assertTrue(consumed['fixture_action_consumable'])
        b.context = b.advance(b.context, action='write')
        self.reject(b, b.envelope('consume'), 'handling-consumer-binding')
        b = ready('authorized')
        b.b.root = b.b.advance(b.b.root, state='suspended')
        self.reject(b, b.envelope('consume'))

    def test_old_ct15_authorize_idempotency_cannot_rebind_new_handling(self):
        b = ready('handled')
        first_envelope = b.envelope('authorize')
        first = b.m.apply(first_envelope)
        b.authorization = b.b.decision = first['authorization']
        original_handling = b.handling
        renewed = b.apply('handle')
        self.assertEqual(renewed['outcome'], 'allowed')
        self.assertNotEqual(b.handling, original_handling)
        old_request = copy.deepcopy(first_envelope)
        old_request['request']['idempotency'] = 'ct22-new-outer-replay'
        old_request['request']['handling'] = b.handling
        old_request['database'] = b.db()
        old_request = b.sign(old_request)
        self.reject(b, old_request, 'authorization-rebind')
        bound = b.m.resolve(first['binding'], 'handling-authorization-binding')
        self.assertEqual(bound['handling'], original_handling)

    def test_current_handling_must_revalidate_every_bound_input(self):
        codes = dict(classification='classification-not-current-positive',
                     **{key:'stale-reference' for key in ('classifier-policy','registry','predicate','context','subject')})
        for changed in ('classification', 'classifier-policy', 'registry', 'predicate', 'context', 'subject'):
            with self.subTest(changed=changed):
                b = ready('authorized')
                subject = b.subjects[0]
                if changed == 'classification': b.apply('classify')
                elif changed == 'classifier-policy': b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)])
                elif changed == 'registry': b.registry = b.advance(b.registry)
                elif changed == 'predicate':
                    ref = b.m.resolve(b.handling, 'data-handling-decision')['request']['predicates'][0]
                    b.advance(ref)
                elif changed == 'context': b.advance(b.context)
                else: b.advance(subject, content_digest=c.digest('new-content'))
                self.reject(b, b.envelope('consume'), codes[changed])

    def test_data_identity_representation_cannot_be_recycled(self):
        b = ready('classified'); subject = b.subjects[0]
        b.advance(subject, representation='bytes')
        self.reject(b, b.envelope('classify'), 'data-identity-recycle')

    def test_nested_actual_ct15_request_is_bound_to_outer_action(self):
        b = ready('handled')
        wrong = b.envelope('authorize')
        wrong['request']['authorization_request']['subject'] = t.ext('requested-operation', 'other')
        wrong = b.sign(wrong)
        self.reject(b, wrong, 'authorization-request-binding')
        self.assertEqual(b.m._auth.history(), b.bootstrap)

    def test_atomic_publication_failure_preserves_ct15_history(self):
        for operation in ('handle', 'authorize'):
            with self.subTest(operation=operation):
                b = ready('classified' if operation == 'handle' else 'handled')
                envelope = b.envelope(operation)
                before = b.m._auth.history()
                original = c.record
                def fail(kind, *args, **kwargs):
                    if kind == 'data-publication-intent': raise v.Rejection('synthetic', 'late-publication')
                    return original(kind, *args, **kwargs)
                with patch.object(c, 'record', side_effect=fail): self.reject(b, envelope, 'late-publication')
                self.assertEqual(b.m._auth.history(), before)
                self.assertTrue(b.m.apply(envelope)['fixture_conformant'])

    def test_exact_replay_detached_recovery_and_tamper(self):
        b = ready('handled'); envelope = b.envelope('authorize')
        result = b.m.apply(envelope)
        before = (b.m.snapshot(), b.m.history())
        returned = b.m.apply(envelope)
        self.assertEqual(returned, result)
        returned['records'].clear()
        self.assertEqual((b.m.snapshot(), b.m.history()), before)
        detached = v.Model(b.source, b.bootstrap, b.m.history(), schemas=SCHEMAS)
        self.assertEqual(detached.apply(envelope), result)
        bad = copy.deepcopy(envelope); bad['request']['handling'] = t.ext('data-handling-decision','other')
        bad = b.sign(bad)
        self.reject(b, bad, 'idempotency-conflict')

    def test_schema_is_closed_and_bounded(self):
        b = Builder(); valid = b.envelope('classify'); SCHEMAS.check(valid)
        for target in ('request','database'):
            with self.subTest(target=target):
                bad = copy.deepcopy(valid); bad[target]['secret'] = 'forbidden'
                if target == 'request': bad = b.sign(bad)
                self.reject(b, bad, 'schema' if target == 'request' else 'database-shape')
        bad = copy.deepcopy(valid); bad['request']['subject']['revision'] = '1\n'; bad = b.sign(bad)
        self.reject(b, bad, 'schema')
        bad = copy.deepcopy(valid); bad['request']['idempotency'] = 'x' * 70000
        self.reject(b, bad)

    def test_classification_output_and_handling_are_not_grants(self):
        b = ready('handled')
        self.assertFalse(b.m.snapshot().get('data_access', False))
        for e in b.m.history():
            outcome = b.m._replays[(e['request']['issuer'], e['request']['idempotency'])][1]
            self.assertFalse(outcome['operation_authorized'])
            self.assertFalse(outcome['dispatch'])
            self.assertFalse(outcome['data_access'])

    def test_governed_registry_can_add_new_class_without_wildcard(self):
        b = Builder(); subject = b.subjects[0]
        added = ['data.class','fixture.owner','new-governed']
        entries = v.ordered(b.body(b.registry)['entries'] +
            [dict(class_ref=added, representations=['text'])])
        b.registry = b.advance(b.registry, entries=entries)
        ev = b.advance(b.evidences[c.key(subject)][0], registry=b.registry, classes=[added])
        b.evidences[c.key(subject)] = [ev]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], registry=b.registry,
            evidence=[ev], output_sets=[[added]])
        result = b.apply('classify', outputs=[added])
        self.assertEqual((result['outcome'], result['outputs']), ('classified', [added]))
        self.assertEqual(b.apply('handle')['outcome'], 'allowed')

    def test_retired_or_illegal_class_does_not_issue_classified(self):
        b = Builder(); subject = b.subjects[0]
        b.registry = b.advance(b.registry, retired=[CLASS_INTERNAL])
        ev = b.advance(b.evidences[c.key(subject)][0], registry=b.registry)
        b.evidences[c.key(subject)] = [ev]
        b.policies[c.key(subject)] = b.advance(b.policies[c.key(subject)], registry=b.registry, evidence=[ev])
        self.reject(b, b.envelope('classify'), 'class-recycle-or-duplicate')
        b = Builder(); bad = b.envelope('classify', outputs=[['data.class','fixture.owner']])
        self.reject(b, bad, 'schema')

    def test_empty_classified_output_and_reference_tamper_preserve_head(self):
        b = ready('classified'); subject = b.subjects[0]; head = b.classifications[c.key(subject)]
        self.reject(b, b.envelope('classify', outputs=[]), 'classification-output-binding')
        bad = b.envelope('classify')
        bad['request']['evidence'][0]['revision'] = '2'; bad = b.sign(bad)
        self.reject(b, bad)
        bad = b.envelope('classify')
        bad['request']['evidence'][0]['digest'] = c.digest('wrong'); bad = b.sign(bad)
        self.reject(b, bad)
        self.assertEqual(b.m._classifications[c.slot(subject)], head)

    def test_payload_digest_tamper_fails_without_changing_heads(self):
        b = ready('classified'); subject = b.subjects[0]
        bad = b.envelope('classify')
        bad['payload_digest'] = c.digest('tampered')
        self.reject(b, bad, 'payload-digest')
        self.assertEqual(b.m._classifications[c.slot(subject)], b.classifications[c.key(subject)])


CASES = {
    'classification-handling-final-auth': 'test_full_chain_smoke',
    'same-bytes-distinct-sources': 'test_two_sources_same_bytes_remain_distinct',
    'canonical-multi-evidence': 'test_multiple_evidence_and_outputs_use_canonical_total_order',
    'malformed-sequence-preserves-head': 'test_malformed_evidence_sequences_preserve_positive_head',
    'evidence-binding': 'test_evidence_binding_mismatch_is_rejected_not_new_head',
    'incomplete-evidence': 'test_incomplete_evidence_signs_empty_unresolved',
    'registry-and-mapping': 'test_registry_and_mapping_unknowns_are_unresolved',
    'negative-successor-cas': 'test_classification_negative_successor_and_cas',
    'detached-highwater': 'test_classification_highwater_omission_survives_recovery',
    'complete-handling-coverage': 'test_handling_requires_complete_decision_sequence',
    'bare-label-rejected': 'test_bare_label_is_not_handling_decision',
    'predicate-exact-binding': 'test_predicate_sequence_must_match_exact_classifications',
    'actual-final-authorization': 'test_final_authorization_requires_real_current_handling',
    'ct15-narrowing': 'test_ct15_can_still_narrow_allowed_handling',
    'action-boundary-drift': 'test_current_handling_must_revalidate_every_bound_input',
    'old-ct15-idempotency-no-rebind': 'test_old_ct15_authorize_idempotency_cannot_rebind_new_handling',
    'late-publication-atomic': 'test_atomic_publication_failure_preserves_ct15_history',
    'detached-replay': 'test_exact_replay_detached_recovery_and_tamper',
    'governed-open-new-class': 'test_governed_registry_can_add_new_class_without_wildcard',
    'closed-schema-and-bounds': 'test_schema_is_closed_and_bounded',
}


def run_cases():
    v.need(v.common.read_json(v.ROOT / 'fixtures/cases.json') == {'cases': CASES}, 'fixture-index')
    suite = unittest.TestSuite(DataHandlingTests(name) for name in CASES.values())
    result = unittest.TestResult(); suite.run(result)
    v.need(result.wasSuccessful(), 'fixture-failure: ' + str(result.errors + result.failures))
    return dict(scenarios=result.testsRun, fixture_conformant=True, **v.NO_GRANTS)
