"""Finite protected Skill-safety inputs with actual CT13 package consumption."""
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import validate_skill_safety as v

c = v.c
sys.modules['validate_skill'] = v.s
t = v.launcher.load_checked('_ct28_fixture_skill', v.ROOT.parent / 'skill_v1/tests/test_skill_contract.py',
    '7054fb3d809358a2ec554b74ec8dc5236b04e83f7145839feb2b98884d53ef51')
ROOT = Path(__file__).resolve().parents[1]


def mode(name):
    return ['interpretation.mode', 'veronica', name, '1']


class Builder:
    def __init__(self, nested=True, behaviors=None, action='inspect', requested_mode='parse',
                 intent_mutator=None, source_factory=None):
        self.b, self.source = (source_factory() if source_factory is not None else
                               t.ready(nested, behaviors))
        self.m = v.Model(self.source.history(), schemas=v.Schemas())
        self.scope, self.actor, self.now = t.scope(), t.actor(), 10
        self.records, self.current, self.sequence = [], [], 0
        self.package = self.source.resolve(self.b.subject, 'skill-revision')
        sources = v.ordered(list({c.key(x): x for n in self.package['manifest']['contents']
                                  for x in n['provenance']}.values()))
        lineage = v.ordered(list({c.key(x): x for n in self.package['manifest']['contents']
                                  for x in n['lineage']}.values()))
        self.destination = dict(ref=t.ext('skill-destination'), scope=self.scope, actor=self.actor)
        self.origin = dict(sources=sources, lineage=lineage, signer=t.ext('skill-signer'))
        self.intent = dict(action=action, purpose='inspect package', destination=self.destination,
            mode=mode(requested_mode), capabilities=[], isolation=t.ext('isolation-profile'),
            scopes={k: [] for k in ('credential','network','file','process','data')},
            origin=self.origin, dependency_roots=[], dynamic_loads=[])
        if intent_mutator is not None: intent_mutator(self.intent)
        base = dict(scope=self.scope, actor=self.actor, valid_from=0, expires_at=100)
        self.context = self.add('skill-safety-context', 'context', dict(base,
            issuer='protected-skill-intent', subject=self.b.subject, intent=copy.deepcopy(self.intent), state='active'))
        self.authority = t.ext('supply-chain-authority')
        self.dependencies = []
        for ref in self.intent['dependency_roots']:
            self.dependencies.append(self.add('skill-dependency', ref['id'], dict(base,
                issuer='protected-supply-chain', context=self.context, dependency=ref,
                content_digest=c.digest(['dependency', ref]), byte_length=1,
                source=self.origin['sources'][0], signer=self.origin['signer'],
                children=[], state='immutable')))
        self.dependencies = v.ordered(self.dependencies)
        self.coverage = v.ordered(self.package['closure'] + self.intent['dependency_roots'])
        self.evidence = self.add('skill-safety-evidence', 'evidence', dict(base,
            issuer='protected-supply-chain', context=self.context, authority=self.authority,
            attestation=t.ext('supply-chain-attestation'), origin=copy.deepcopy(self.origin),
            dependencies=copy.deepcopy(self.dependencies),
            coverage=copy.deepcopy(self.coverage), capabilities=copy.deepcopy(self.intent['capabilities']),
            isolation=self.intent['isolation'], scopes=copy.deepcopy(self.intent['scopes']),
            dynamic_loads=copy.deepcopy(self.intent['dynamic_loads']), state='complete',
            finding='clear', provenance='verified', revocation='clear', uncertainties=[]))
        self.upstream = []
        for kind, (issuer, positive) in v.ROLES.items():
            if kind == 'artifact-scan-decision': continue
            decision = t.ext(kind, kind)
            ref = self.add('skill-prerequisite', kind, dict(base, issuer=issuer, context=self.context,
                package=self.b.subject, subject=self.b.subject, decision=decision, outcome=positive,
                action=action, purpose=self.intent['purpose'], destination=self.destination,
                mode=self.intent['mode'] if kind == 'content-interpretation-safety-decision' else None,
                coverage=copy.deepcopy(self.package['closure']), dependencies=[], state='active'))
            self.upstream.append(ref)
        self.upstream = v.ordered(self.upstream)
        self.mappings = []
        self.policy = self.add('skill-safety-policy', 'policy', dict(base,
            issuer='BP03R3-SkillSafety', context=self.context, actions=[action], modes=[self.intent['mode']],
            classifications=['declarative_only','executable_bearing'],
            capabilities=copy.deepcopy(self.intent['capabilities']),
            isolation=[self.intent['isolation']], scopes=copy.deepcopy(self.intent['scopes']),
            sources=copy.deepcopy(sources), signers=[self.origin['signer']],
            evidence_authority=self.authority, evidence=[self.evidence], dependencies=copy.deepcopy(self.dependencies),
            upstream=copy.deepcopy(self.upstream), mappings=[], scan_required=False,
            effect='allow', state='active'))
        self.decision = None

    def add(self, kind, name, body):
        revision = str(1 + max([int(row['ref']['revision']) for row in self.records
            if c.slot(row['ref']) == (kind, name)] or [0]))
        row = c.record(kind, name, body, revision)
        self.records.append(row)
        self.current = [ref for ref in self.current if c.slot(ref) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']

    def body(self, ref):
        return copy.deepcopy(next(row['payload'] for row in self.records if row['ref'] == ref))

    def advance(self, ref, **changes):
        return self.add(ref['kind'], ref['id'], dict(self.body(ref), **changes))

    def advance_evidence(self, **changes):
        next_revision = str(int(self.evidence['revision']) + 1)
        changes.setdefault('attestation', t.ext('supply-chain-attestation', 'revision-' + next_revision))
        self.evidence = self.advance(self.evidence, **changes)
        self.policy = self.advance(self.policy, evidence=[self.evidence])
        return self.evidence

    def advance_upstream(self, kind, **changes):
        prior = next(ref for ref in self.upstream if self.body(ref)['decision']['kind'] == kind)
        current = self.advance(prior, **changes)
        self.upstream = v.ordered([current if ref == prior else ref for ref in self.upstream])
        self.policy = self.advance(self.policy, upstream=copy.deepcopy(self.upstream))
        return current

    def db(self, skill_database=None):
        skill = skill_database or self.b.envelope('consume')['database']
        return dict(records=copy.deepcopy(self.records), current=copy.deepcopy(self.current),
                    skill=copy.deepcopy(skill))

    def envelope(self, operation='decide', **changes):
        self.sequence += 1
        q = dict(operation=operation, issuer='BP03R3-SkillSafety' if operation == 'decide' else 'CT28-Adapter',
                 idempotency='ct28-' + str(self.sequence), scope=copy.deepcopy(self.scope),
                 actor=copy.deepcopy(self.actor), now=self.now)
        source = None
        if operation == 'decide':
            source = self.b.envelope('consume')
            q.update(context=self.context, policy=self.policy, evidence=[self.evidence],
                dependencies=copy.deepcopy(self.dependencies), upstream=copy.deepcopy(self.upstream),
                mappings=copy.deepcopy(self.mappings), coverage=copy.deepcopy(self.coverage),
                classification_request=source['request'], expected=self.m._heads.get(c.slot(self.context)),
                expires_at=90, reason='exact current package and finite protected safety inputs')
        elif operation == 'consume':
            q.update(context=self.context, decision=self.decision, subject=self.b.subject,
                     action=self.intent['action'], purpose=self.intent['purpose'],
                     destination=self.destination, mode=self.intent['mode'])
        elif operation == 'skill':
            source = changes.pop('skill_envelope', self.b.envelope('classify'))
            q['skill_request'] = copy.deepcopy(source['request'])
        else:
            raise AssertionError(operation)
        q.update(changes)
        q['source_base'] = self.m._base
        e = dict(database=self.db(source['database'] if source is not None else None), request=q)
        q['input_cut'] = v.input_cut(e['database'], self.m._base)
        e['payload_digest'] = c.digest(q)
        return e

    def apply(self, operation='decide', **changes):
        result = self.m.apply(self.envelope(operation, **changes))
        if operation == 'decide': self.decision = result['decision']
        return result


class SkillSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def state(self, b):
        m, skill = b.m, b.m._skill
        lineage = None if skill._lineage is None else {
            k: x for k, x in vars(skill._lineage).items() if k != '_schemas'}
        return copy.deepcopy((m.snapshot(), m.history(), m._bindings, m._replays, m._observed,
            m._slots, m._identities, m._attestations, m._now, m._bytes,
            skill.snapshot(), skill.history(), skill._bindings, skill._replays,
            skill._observed_heads, skill._attestations, skill._attestation_conflicts,
            skill._heads, skill._decisions, skill._bytes, lineage))

    def reject(self, b, envelope, code=None):
        before, supplied = self.state(b), copy.deepcopy(envelope)
        with self.assertRaises(v.Rejection) as caught: b.m.apply(envelope)
        if code is not None: self.assertEqual(caught.exception.code, code)
        self.assertEqual(self.state(b), before)
        self.assertEqual(envelope, supplied)

    @staticmethod
    def resign(b, e):
        e['request']['input_cut'] = v.input_cut(e['database'], b.m._base)
        e['payload_digest'] = c.digest(e['request'])
        return e

    def test_declarative_full_package_is_satisfied_predicate_only(self):
        b = Builder()
        self.assertEqual(len(b.package['manifest']['contents']), 2)
        result = b.apply()
        self.assertEqual(result['outcome'], 'satisfied')
        self.assertEqual(b.m._skill.consume(b.b.envelope('consume'))['outcome'], 'declarative_only')
        used = b.apply('consume')
        self.assertTrue(used['fixture_skill_safety_satisfied'])
        for output in (result, used):
            self.assertTrue(output['fixture_conformant'])
            self.assertFalse(any(output[k] for k in v.NO_GRANTS))

    def test_executable_bearing_exact_policy_may_satisfy_without_execution(self):
        b = Builder(behaviors={'embedded':'script'}, action='execute', requested_mode='execute')
        self.assertEqual(b.m._skill.consume(b.b.envelope('consume'))['outcome'], 'executable_bearing')
        result = b.apply()
        self.assertEqual(result['outcome'], 'satisfied')
        self.assertFalse(result['execution'])
        self.assertFalse(b.apply('consume')['dispatch'])

    def test_unresolved_ct13_classification_cannot_satisfy(self):
        b = Builder(behaviors={'embedded':'dynamic_download'})
        self.assertEqual(b.m._skill.consume(b.b.envelope('consume'))['outcome'], 'unresolved')
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'], 'classification-unresolved')
        self.reject(b, b.envelope('consume'), 'safety-not-current-positive')

    def test_policy_denial_is_negative_successor_and_old_positive_stops(self):
        b = Builder(); first = b.apply()
        b.policy = b.advance(b.policy, effect='deny')
        second = b.apply()
        self.assertEqual(second['outcome'], 'denied')
        self.assertEqual(b.m.resolve(second['decision'], 'skill-safety-decision')['previous'], first['decision'])
        self.reject(b, b.envelope('consume', decision=first['decision']), 'safety-not-current-positive')
        self.reject(b, b.envelope('consume'), 'safety-not-current-positive')

    def test_unknown_and_revoked_evidence_never_satisfy(self):
        b = Builder()
        b.advance_evidence(finding='unknown', uncertainties=['unexamined-source'])
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        b.advance_evidence(finding='clear', uncertainties=[], revocation='revoked')
        self.assertEqual(b.apply()['outcome'], 'denied')

    def test_missing_and_negative_upstream_projection_never_satisfy(self):
        b = Builder()
        missing = next(ref for ref in b.upstream if b.body(ref)['decision']['kind'] == 'privacy-access-decision')
        b.upstream.remove(missing)
        b.policy = b.advance(b.policy, upstream=copy.deepcopy(b.upstream))
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'], 'upstream-coverage')
        b.upstream = v.ordered(b.upstream + [missing])
        b.policy = b.advance(b.policy, upstream=copy.deepcopy(b.upstream))
        b.advance_upstream('privacy-access-decision', outcome='denied')
        self.assertEqual(b.apply()['outcome'], 'denied')

    def test_interpretation_mode_projection_is_exact_and_not_dispatch(self):
        b = Builder(action='execute', requested_mode='execute')
        self.assertEqual(b.apply()['outcome'], 'satisfied')
        b.advance_upstream('content-interpretation-safety-decision', mode=mode('parse'))
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'],
                         'interpretation-mode-coverage')
        self.assertFalse(result['dispatch'])

    def test_execute_action_with_other_mode_is_not_satisfied(self):
        b = Builder(action='execute', requested_mode='parse')
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'],
                         'interpretation-mode-coverage')

    def test_signer_and_source_policy_conflicts_are_unresolved(self):
        b = Builder()
        b.policy = b.advance(b.policy, signers=[t.ext('skill-signer', 'other')])
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'], 'signer-conflict')
        b.policy = b.advance(b.policy, signers=[b.origin['signer']], sources=b.origin['sources'][:1])
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'], 'source-conflict')

    def test_exact_capability_isolation_and_scope_ceiling(self):
        def amend(intent):
            intent['capabilities'] = [t.ext('requested-capability', 'script')]
            intent['scopes']['network'] = [t.ext('network-scope', 'allowed')]
        b = Builder(behaviors={'embedded':'script'}, action='execute', requested_mode='execute',
                    intent_mutator=amend)
        self.assertEqual(b.apply()['outcome'], 'satisfied')
        b.policy = b.advance(b.policy, capabilities=[])
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        b.policy = b.advance(b.policy, capabilities=copy.deepcopy(b.intent['capabilities']),
                             scopes={**b.intent['scopes'], 'network': []})
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'], 'scope-coverage')

    def test_closed_immutable_dependency_and_mutation(self):
        dependency = t.ext('dependency-revision', 'library')
        b = Builder(intent_mutator=lambda intent: intent.update(
            dependency_roots=[dependency], dynamic_loads=[dependency]))
        self.assertIn(dependency, b.coverage)
        self.assertEqual(b.apply()['outcome'], 'satisfied')
        prior = b.dependencies[0]
        changed = b.advance(prior, state='mutable')
        b.dependencies = [changed]
        b.policy = b.advance(b.policy, dependencies=[changed])
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'],
                         'dependency-not-immutable')

    def test_dynamic_download_outside_declared_dependency_closure(self):
        outside = t.ext('dependency-revision', 'downloaded')
        b = Builder(intent_mutator=lambda intent: intent.update(dynamic_loads=[outside]))
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'],
                         'dynamic-load-outside-closure')

    def test_dependency_and_upstream_cycles_reject_before_issuing_head(self):
        dependency = t.ext('dependency-revision', 'cyclic')
        b = Builder(intent_mutator=lambda intent: intent.update(dependency_roots=[dependency]))
        prior = b.dependencies[0]
        changed = b.advance(prior, children=[dependency])
        # Present a first observation of a cycle, without a conflicting older payload.
        b.records = [row for row in b.records if row['ref'] != prior]
        b.dependencies = [changed]
        b.policy = b.advance(b.policy, dependencies=[changed])
        self.reject(b, b.envelope(), 'dependency-cycle')
        self.assertFalse(b.m._heads)
        other = Builder()
        ref = next(x for x in other.upstream if other.body(x)['decision']['kind'] == 'content-safety-decision')
        decision = other.body(ref)['decision']
        other.advance_upstream('content-safety-decision', dependencies=[decision])
        self.reject(other, other.envelope(), 'upstream-cycle')
        self.assertFalse(other.m._heads)

    def test_downstream_safety_dependency_is_forbidden_even_if_other_input_missing(self):
        b = Builder()
        b.advance_upstream('content-safety-decision',
                           dependencies=[t.ext('skill-safety-decision', 'future')])
        e = b.envelope()
        e['database']['records'] = [row for row in e['database']['records'] if row['ref'] != b.evidence]
        e['database']['current'].remove(b.evidence)
        self.reject(b, self.resign(b, e), 'governance-cycle')

    def test_scan_requires_exact_mapping_for_each_content_node(self):
        b = Builder()
        artifact = t.ext('artifact-revision', 'scanned')
        scan = b.add('skill-prerequisite', 'scan', dict(scope=b.scope, actor=b.actor,
            valid_from=0, expires_at=100, issuer='BP03R3-ArtifactScan', context=b.context,
            package=b.b.subject, subject=artifact,
            decision=t.ext('artifact-scan-decision', 'scan'), outcome='passed',
            action=b.intent['action'], purpose=b.intent['purpose'], destination=b.destination,
            mode=None, coverage=copy.deepcopy(b.package['closure']), dependencies=[], state='active'))
        b.upstream = v.ordered(b.upstream + [scan])
        b.policy = b.advance(b.policy, upstream=copy.deepcopy(b.upstream), scan_required=True)
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        for node in b.package['manifest']['contents']:
            content = node['subject']
            ref = b.add('skill-scan-mapping', 'map-' + content['id'], dict(scope=b.scope,
                actor=b.actor, valid_from=0, expires_at=100, issuer='BP02', context=b.context,
                package=b.b.subject, content=content, artifact=artifact,
                content_digest=node['content_digest'], byte_length=node['content_length'], state='accepted'))
            b.mappings.append(ref)
        b.mappings = v.ordered(b.mappings)
        b.policy = b.advance(b.policy, mappings=copy.deepcopy(b.mappings))
        self.assertEqual(b.apply()['outcome'], 'satisfied')
        wrong_artifact = t.ext('artifact-revision', 'equal-bytes-other-identity')
        replaced = b.advance(b.mappings[0], artifact=wrong_artifact)
        b.mappings = v.ordered([replaced if x == b.mappings[0] else x for x in b.mappings])
        b.policy = b.advance(b.policy, mappings=copy.deepcopy(b.mappings))
        self.assertEqual(b.apply()['outcome'], 'unresolved')

    def test_same_bytes_in_another_skill_cannot_reuse_classification_or_safety(self):
        b = Builder(nested=False)
        first = b.b.subject
        other = b.b.envelope('revise', name='other', expected=None)
        created = b.m.apply(b.envelope('skill', skill_envelope=other))['skill_result']['revision']
        self.assertEqual(b.m._skill.resolve(first, 'skill-revision')['manifest_digest'],
                         b.m._skill.resolve(created, 'skill-revision')['manifest_digest'])
        self.assertNotEqual(first['id'], created['id'])
        b.b.subject = created
        self.reject(b, b.envelope(), 'classification-binding')
        self.assertFalse(b.m._heads)

    def test_initial_and_successor_cas_and_idempotency(self):
        b = Builder()
        stale_initial = b.envelope()
        first = b.apply()
        self.reject(b, stale_initial, 'safety-expected-current')
        successor = b.envelope()
        result = b.m.apply(successor)
        self.assertEqual(result, b.m.apply(copy.deepcopy(successor)))
        self.assertEqual(result['decision']['revision'], '2')
        changed = copy.deepcopy(successor); changed['request']['reason'] = 'different'
        self.reject(b, self.resign(b, changed), 'idempotency-conflict')
        self.assertNotEqual(first['decision'], result['decision'])

    def test_expired_and_wrong_consumer_binding_reject_atomically(self):
        b = Builder(); b.apply()
        self.reject(b, b.envelope('consume', mode=mode('execute')), 'safety-consumer-binding')
        self.reject(b, b.envelope('consume', now=90), 'safety-expired')

    def test_history_reconstruction_and_damaged_head(self):
        b = Builder(); first = b.apply()
        restored = v.Model(b.source.history(), b.m.history(), schemas=v.Schemas())
        self.assertEqual(restored.snapshot(), b.m.snapshot())
        self.assertEqual(restored._heads[c.slot(b.context)], first['decision'])
        b.m._heads[c.slot(b.context)] = None
        self.reject(b, b.envelope(), 'damaged-safety-head')

    def test_zero_byte_content_and_claimed_media_do_not_grant_use(self):
        def zero_source():
            skill, model = t.Builder(False), v.s.Model(schemas=t.SCHEMAS)
            skill.root = skill.content('empty', b'', media_claim='application/x-executable')
            skill.entries, skill.closure = [dict(name='SKILL.md', content=skill.root)], [skill.root]
            skill.publish(model); skill.observe(); skill.classify(model)
            return skill, model
        b = Builder(source_factory=zero_source)
        self.assertEqual(b.package['manifest']['total_length'], 0)
        self.assertEqual(b.apply()['outcome'], 'satisfied')
        self.assertFalse(b.apply('consume')['execution'])

    def test_embedded_ct13_input_schemas_equal_locked_source(self):
        own = v.common.read_json(ROOT / 'schemas/skill_safety.schema.json')['$defs']
        source = v.common.read_json(v.s.ROOT / 'schemas/skill.schema.json')['$defs']
        def unprefix(value):
            if type(value) is dict:
                return {k: ('#/$defs/' + x[13:] if k == '$ref' and type(x) is str and
                            x.startswith('#/$defs/ct13_') else unprefix(x)) for k, x in value.items()}
            if type(value) is list: return [unprefix(x) for x in value]
            return value
        for name in ('database','request','envelope'):
            self.assertEqual(unprefix(own['ct13_' + name]), source[name])

    def test_classification_input_drift_and_known_high_revision_cannot_restore_pass(self):
        b = Builder(); b.apply()
        old_classifier = b.b.advance_classifier()
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'],
                         'classification-input-drift')
        b.b.classifier = old_classifier
        b.b.records = [row for row in b.b.records if row['ref']['kind'] != 'classifier' or
                       row['ref'] == old_classifier]
        b.b.current = [old_classifier if ref['kind'] == 'classifier' else ref for ref in b.b.current]
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.reject(b, b.envelope('consume', decision=b.m._heads[c.slot(b.context)]),
                    'safety-not-current-positive')

    def test_late_failure_after_actual_ct13_source_update_is_atomic(self):
        b = Builder()
        new_revision = b.b.envelope('revise', name='another', expected=None)
        outer = b.envelope('skill', skill_envelope=new_revision)
        original = c.record
        def late(kind, *args, **kwargs):
            if kind == 'skill-safety-publication-intent':
                raise v.Rejection('fixture', 'late-publication')
            return original(kind, *args, **kwargs)
        before = self.state(b)
        with patch.object(c, 'record', side_effect=late):
            with self.assertRaises(v.Rejection) as caught: b.m.apply(outer)
        self.assertEqual(caught.exception.code, 'late-publication')
        self.assertEqual(self.state(b), before)
        self.assertNotEqual(b.m.apply(outer)['skill_result']['revision'], b.b.subject)

    def test_attestation_rebind_and_noncanonical_request_are_atomic(self):
        b = Builder()
        b.advance_evidence(finding='unknown', attestation=b.body(b.evidence)['attestation'])
        self.reject(b, b.envelope(), 'attestation-rebind')
        other = Builder(); other.apply()
        for field, values in (('coverage', list(reversed(other.coverage))),
                              ('upstream', other.upstream + other.upstream[:1])):
            with self.subTest(field=field):
                e = other.envelope(); e['request'][field] = values
                self.reject(other, self.resign(other, e), 'noncanonical-sequence')

    def test_same_tenant_other_principal_cannot_occupy_initial_or_successor_head(self):
        for existing in (False, True):
            b = Builder()
            if existing: b.apply()
            e = b.envelope()
            principal = ['ct02.fixture.principal', 'fixture.owner', 'principal-other']
            e['database']['skill']['lineage']['nodes'].append(dict(
                kind='principal', identity=principal, parent=t.scope()['tenant']))
            e['database']['skill']['lineage']['authenticated_actors'].append(
                dict(kind='tenant_principal', identity=principal))
            e['request']['actor']['principal'] = principal
            self.reject(b, self.resign(b, e), 'input-lineage')
            self.assertEqual(b.apply()['outcome'], 'satisfied')

    def test_missing_owner_context_does_not_take_head(self):
        b = Builder()
        e = b.envelope()
        e['database']['records'] = [row for row in e['database']['records'] if row['ref'] != b.context]
        e['database']['current'].remove(b.context)
        self.reject(b, self.resign(b, e), 'input-missing')
        self.assertEqual(b.apply()['outcome'], 'satisfied')

    def test_omitted_child_coverage_is_not_complete_safety(self):
        b = Builder()
        result = b.apply(coverage=[b.package['closure'][0]])
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(result['decision'], 'skill-safety-decision')['reason'],
                         'evidence-coverage')

    def test_bad_schema_and_source_digest_preserve_all_state(self):
        b = Builder(); b.apply()
        malformed = b.envelope(); del malformed['request']['classification_request']
        self.reject(b, malformed, 'schema')
        bad_digest = b.envelope(); bad_digest['payload_digest'] = c.digest('wrong request')
        self.reject(b, bad_digest, 'payload-digest')

    def test_visible_newer_policy_cannot_be_hidden_by_current_pointer_or_omission(self):
        b = Builder(); first = b.apply(); old = b.policy
        newer = b.advance(old, effect='deny')
        b.current = [old if ref == newer else ref for ref in b.current]
        result = b.apply()
        self.assertEqual(result['outcome'], 'unresolved')
        self.assertEqual(b.m._observed[c.slot(old)], int(newer['revision']))
        b.records = [row for row in b.records if row['ref'] != newer]
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        self.reject(b, b.envelope('consume', decision=first['decision']), 'safety-not-current-positive')

    def test_negative_classification_cannot_hide_known_forbidden_graph_branch(self):
        for existing in (False, True):
            b = Builder()
            if existing: b.apply()
            b.b.observe({'embedded':'dynamic_download'})
            issued = b.apply('skill')['skill_result']
            b.b.classification = issued['classification']
            self.assertEqual(issued['outcome'], 'unresolved')
            missing = t.ext('artifact-scan-decision','missing-branch')
            produced = t.ext('skill-safety-decision','produced')
            b.advance_upstream('content-safety-decision', dependencies=v.ordered([missing,produced]))
            self.reject(b,b.envelope(),'governance-cycle')
            self.reject(b,b.envelope(upstream=[]),'policy-set-binding')

    def test_cached_source_wrapper_and_late_safety_publication_do_not_advance_state(self):
        b = Builder()
        source = b.b.envelope('classify')
        outer = b.envelope('skill', skill_envelope=source)
        result = b.m.apply(outer)
        self.assertEqual(b.m.apply(outer), result)
        self.reject(b,b.envelope('skill',skill_envelope=source),'historical-source-not-fresh')
        b.b.classification = result['skill_result']['classification']
        original = c.record; request = b.envelope()
        def fail(kind,*args,**kwargs):
            if kind == 'skill-safety-publication-intent': raise v.Rejection('fixture','late-safety-publication')
            return original(kind,*args,**kwargs)
        before = self.state(b)
        with patch.object(c,'record',side_effect=fail):
            with self.assertRaises(v.Rejection): b.m.apply(request)
        self.assertEqual(self.state(b),before)
        self.assertEqual(b.m.apply(request)['outcome'],'satisfied')

    def test_dependency_payload_is_immutable_and_new_observation_needs_new_evidence(self):
        dependency = t.ext('dependency-revision','library')
        b = Builder(intent_mutator=lambda intent:intent.update(dependency_roots=[dependency]))
        b.apply()
        old = b.dependencies[0]
        changed = b.advance(old,content_digest=c.digest('changed bytes'),byte_length=42)
        b.dependencies = [changed]; b.policy = b.advance(b.policy,dependencies=[changed])
        b.records = [row for row in b.records if row['ref'] != old]
        self.reject(b,b.envelope(),'dependency-content-rebind')
        other = Builder(intent_mutator=lambda intent:intent.update(dependency_roots=[dependency]))
        other.apply()
        changed = other.advance(other.dependencies[0],expires_at=110)
        other.dependencies = [changed]; other.policy = other.advance(other.policy,dependencies=[changed])
        self.assertEqual(other.apply()['outcome'],'unresolved')
        other.advance_evidence(dependencies=[changed])
        self.assertEqual(other.apply()['outcome'],'satisfied')

    def test_all_reference_sets_forbid_two_revisions_of_one_logical_identity(self):
        b = Builder(); old = b.origin['signer']; other = dict(old,revision='2',digest=c.digest('signer revision 2'))
        b.policy = b.advance(b.policy,signers=v.ordered([old,other]))
        self.reject(b,b.envelope(),'duplicate-logical-reference')


CASES = {
    'declarative-current-package': 'test_declarative_full_package_is_satisfied_predicate_only',
    'bounded-executable-package': 'test_executable_bearing_exact_policy_may_satisfy_without_execution',
    'unresolved-classification': 'test_unresolved_ct13_classification_cannot_satisfy',
    'negative-successor': 'test_policy_denial_is_negative_successor_and_old_positive_stops',
    'unknown-and-revoked-evidence': 'test_unknown_and_revoked_evidence_never_satisfy',
    'missing-negative-upstream': 'test_missing_and_negative_upstream_projection_never_satisfy',
    'interpretation-mode-projection': 'test_interpretation_mode_projection_is_exact_and_not_dispatch',
    'execute-mode-constraint': 'test_execute_action_with_other_mode_is_not_satisfied',
    'source-signer-conflict': 'test_signer_and_source_policy_conflicts_are_unresolved',
    'capability-isolation-scope': 'test_exact_capability_isolation_and_scope_ceiling',
    'immutable-dependency': 'test_closed_immutable_dependency_and_mutation',
    'outside-dynamic-load': 'test_dynamic_download_outside_declared_dependency_closure',
    'dependency-and-upstream-cycle': 'test_dependency_and_upstream_cycles_reject_before_issuing_head',
    'downstream-governance-cycle': 'test_downstream_safety_dependency_is_forbidden_even_if_other_input_missing',
    'exact-scan-mapping': 'test_scan_requires_exact_mapping_for_each_content_node',
    'same-bytes-other-skill': 'test_same_bytes_in_another_skill_cannot_reuse_classification_or_safety',
    'cas-and-idempotency': 'test_initial_and_successor_cas_and_idempotency',
    'expired-consumer-binding': 'test_expired_and_wrong_consumer_binding_reject_atomically',
    'detached-history-damaged-head': 'test_history_reconstruction_and_damaged_head',
    'zero-byte-and-media-claim': 'test_zero_byte_content_and_claimed_media_do_not_grant_use',
    'embedded-ct13-schema-equivalence': 'test_embedded_ct13_input_schemas_equal_locked_source',
    'classification-high-water': 'test_classification_input_drift_and_known_high_revision_cannot_restore_pass',
    'nested-ct13-late-atomicity': 'test_late_failure_after_actual_ct13_source_update_is_atomic',
    'attestation-and-sequence': 'test_attestation_rebind_and_noncanonical_request_are_atomic',
    'same-tenant-cross-principal': 'test_same_tenant_other_principal_cannot_occupy_initial_or_successor_head',
    'missing-owner-cannot-head': 'test_missing_owner_context_does_not_take_head',
    'omitted-child-coverage': 'test_omitted_child_coverage_is_not_complete_safety',
    'schema-and-digest-atomicity': 'test_bad_schema_and_source_digest_preserve_all_state',
    'protected-policy-high-water': 'test_visible_newer_policy_cannot_be_hidden_by_current_pointer_or_omission',
    'negative-classification-structural-graph': 'test_negative_classification_cannot_hide_known_forbidden_graph_branch',
    'source-cache-and-safety-publication': 'test_cached_source_wrapper_and_late_safety_publication_do_not_advance_state',
    'dependency-content-and-evidence-binding': 'test_dependency_payload_is_immutable_and_new_observation_needs_new_evidence',
    'logical-reference-set-uniqueness': 'test_all_reference_sets_forbid_two_revisions_of_one_logical_identity',
}


def run_cases():
    cases = json.loads((ROOT / 'fixtures/cases.json').read_text())['cases']
    results = []
    for item in cases:
        name, method = item['name'], CASES[item['test']]
        case = SkillSafetyTests(method)
        outcome = unittest.TestResult(); case.run(outcome)
        if outcome.errors or outcome.failures or not outcome.wasSuccessful():
            raise AssertionError(name + ': ' + repr(outcome.errors + outcome.failures))
        results.append(dict(name=name, passed=True))
    return dict(cases=results, scenarios=len(results), fixture_conformant=True,
                contract_issued=False, **v.NO_GRANTS)


if __name__ == '__main__': unittest.main()
