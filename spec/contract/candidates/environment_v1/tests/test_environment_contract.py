"""CT50 finite EnvironmentRevision owner and consumer assertions."""
import copy
import json
import unittest
from pathlib import Path

import validate_environment as v


ACTORS_SHA = '921cc2a7d420c069b637e4a3dda39875357e3a09743c84d841ebf1040e80a437'


def ref(kind, name='one', revision='1', owner='fixture.owner'):
    return dict(kind=kind, owner=owner, id=name, revision=revision,
                digest=v.digest([kind, owner, name, revision]))


def scope(name='p1'):
    other = name == 'p3'
    return dict(kind='principal',
                business_application=['ct02.fixture.business_application', 'fixture.owner', 'b2' if other else 'b1'],
                client_application=['ct02.fixture.client_application', 'fixture.owner', 'c3' if other else 'c1'],
                tenant=['ct02.fixture.tenant', 'fixture.owner', 't3' if other else 't1'],
                principal=['ct02.fixture.principal', 'fixture.owner', name])


def lineage_fixture():
    raw = v.launcher.checked(v.ROOT.parent / 'lineage_v1/fixtures/actors.json', ACTORS_SHA)
    return v.common.parse_json(raw)['context']


def assert_no_grants(test, row):
    for key, value in v.NO_GRANTS.items():
        test.assertIn(key, row)
        test.assertEqual(row[key], value)


class Builder:
    def __init__(self, name='environment-one', usage='restricted-test', principal='p1'):
        self.config = dict(owner_id=name, actor=dict(scope(principal), kind='tenant_principal'),
                           scope=scope(principal), lineage=lineage_fixture(),
                           purpose=ref('assessment-purpose', 'purpose-one'), inputs=v.inputs())
        self.model = v.Model(self.config)
        self.usage = usage
        self.serial = 0
        self.document = self.environment()

    def environment(self, revision='1', facts=None, **changes):
        if facts is None:
            facts = {}
            for field, kind in v.FACTS.items():
                facts[field] = dict(state='known',
                    references=[ref(kind, field)],
                    observations=[ref('environment-observation', 'observed-' + field)])
        content = dict(purpose=copy.deepcopy(self.config['purpose']), usage=self.usage,
                       scope=copy.deepcopy(self.config['scope']), facts=copy.deepcopy(facts),
                       valid_from=0, expires_at=1000)
        content.update(changes)
        return v.make_environment(self.config['owner_id'], content, revision)

    def envelope(self, action='create', data=None, *, document=None, now=None,
                 outcome='permit', cut_state=None, cut_current=None, cut_serial=None,
                 cut_observed=None, cut_expires=1000, authorization=True,
                 authorization_expires=1000, expected='current', idempotency=None,
                 extra=()):
        self.serial += 1
        now = max(1, self.model._now + 1) if now is None else now
        if data is None:
            if action in ('create', 'replace'):
                document = document or self.document
                data = dict(document=copy.deepcopy(document))
            elif action == 'revoke':
                data = dict(environment=copy.deepcopy(self.model._environment),
                            reason=ref('environment-revocation-reason', 'revocation-' + str(self.serial)))
            elif action == 'inspect':
                data = dict(environment=copy.deepcopy(self.model._environment), inputs=v.ordered(list(extra)))
            else:
                raise AssertionError(action)
        if action in ('create', 'replace'):
            document = data['document']
        elif action == 'inspect':
            document = self.model.document(data['environment'])
        cut = None
        if action != 'revoke':
            required = v.required_sources(document, data['inputs'] if action == 'inspect' else ())
            rows = []
            for source in required:
                previous = self.model._source_dispositions.get(v.slot(source))
                rows.append(dict(required=copy.deepcopy(source), issuer=source['owner'],
                                 serial=str(cut_serial if cut_serial is not None else
                                            (previous[0] + 1 if previous else 1)),
                                 current=(None if cut_state in ('missing', 'unknown') else
                                          copy.deepcopy(cut_current if cut_current is not None else source)),
                                 state=cut_state or 'current'))
            cut = dict(environment=v.environment_ref(document), rows=v.ordered(rows),
                       observed_at=now if cut_observed is None else cut_observed,
                       valid_from=0, expires_at=cut_expires)
        q = dict(issuer=v.OWNER, actor=copy.deepcopy(self.config['actor']),
                 scope=copy.deepcopy(self.config['scope']), purpose=copy.deepcopy(self.config['purpose']),
                 idempotency=idempotency or 'ct50-command-' + str(self.serial),
                 expected=self.model._head if expected == 'current' else expected,
                 now=now, action=action, data=copy.deepcopy(data),
                 source_cut_digest=v.digest(cut) if cut is not None else None)
        auth = None
        if action != 'inspect' and authorization:
            head = self.model._auth_head
            auth = dict(issuer='BP03 Authorization Authority',
                        source=ref('authorization-decision', self.config['owner_id'],
                                   str(int(head['revision']) + 1 if head else 1),
                                   'BP03 Authorization Authority'),
                        command=v.command(self.config, q), outcome=outcome,
                        valid_from=0, expires_at=authorization_expires)
        return dict(request=q, authorization=auth, source_cut=cut)

    def apply(self, action='create', **kwargs):
        return self.model.apply(self.envelope(action, **kwargs))

    def create(self):
        result = self.apply()
        assert result['applied'] and result['status'] == 'current'
        return result

    def inspect(self, extra=(), **kwargs):
        return self.apply('inspect', extra=extra, **kwargs)


def test_projections(builder, implementation='implementation-one', outcome='admitted'):
    environment = builder.model._environment
    impl = ref('implementation-revision', implementation)
    common = dict(implementation=impl, environment=environment,
                  purpose=builder.config['purpose'], scope=builder.config['scope'])
    admission = v.projection('test_admission', builder.config['owner_id'] + '-admission',
                             dict(common, outcome=outcome))
    execution = v.projection('test_execution', builder.config['owner_id'] + '-execution',
                             dict(common, admission=admission['ref']))
    return admission, execution


def comparison_inputs(left, right, *, condition='platform', outcome='compatible',
                      independence='compatible', failure_coverage='compatible'):
    la, le = test_projections(left, 'left-implementation')
    ra, re = test_projections(right, 'right-implementation')
    requirements = v.projection('requirements', 'requirements-one', dict(
        profile=ref('profile-revision'), witness=ref('witness-revision'),
        required_conditions=[condition]))
    a = left.model.document(left.model._environment)
    b = right.model.document(right.model._environment)
    comparison = v.projection('comparison', 'comparison-one', dict(
        requirements=requirements['ref'], left_implementation=la['payload']['implementation'],
        right_implementation=ra['payload']['implementation'],
        left_environment=left.model._environment, right_environment=right.model._environment,
        left_admission=la['ref'], right_admission=ra['ref'],
        left_execution=le['ref'], right_execution=re['ref'],
        differences=v.differences(a, b),
        conditions=[dict(condition=condition,
                         left_digest=v.digest(a['content']['facts'][condition]),
                         right_digest=v.digest(b['content']['facts'][condition]), outcome=outcome)],
        independence=independence, failure_coverage=failure_coverage))
    extra = v.projection_refs(la, le, ra, re, requirements, comparison)
    li = left.inspect(extra); ri = right.inspect(extra)
    return requirements, comparison, la, le, ra, re, li, ri


def subject_ref(branch, name):
    return dict(branch=branch, owner=v.s.BRANCH_OWNERS[branch], id=name, revision='1',
                digest=v.digest(['ct50.synthetic.subject', branch, name]))


def deployment_inputs(builder):
    formal = dict(ref=ref('formal-activation-set', 'formal-one'),
                  members=[ref('formal-activation', 'instance-one')])
    facts = copy.deepcopy(builder.document['content']['facts'])
    facts['activation']['references'] = [copy.deepcopy(formal['ref'])]
    builder.document = builder.environment(facts=facts)
    environment = v.environment_ref(builder.document)
    deployment_content = dict(
        kernel=subject_ref('KernelBaselineRevision', 'kernel-one'),
        freeze=ref('kernel-freeze-decision'),
        application=subject_ref('ApplicationBaselineRevision', 'application-one'),
        environment=environment, formal_activation=copy.deepcopy(formal),
        workload=ref('target-workload'), scope=ref('deployment-scope'),
        configurations=[ref('configuration-revision')], resources=[ref('resource-class')],
        failure_domains=[ref('failure-domain')], rollback=ref('rollback-policy'),
        operations=ref('operational-owner'))
    deployment = v.s.make_subject('DeploymentRevision', 'deployment-one', deployment_content)
    deployment_ref = v.s.subject_ref(deployment)
    profile_ref = ref('evaluation-profile', 'profile-one')
    execution_ref = ref('evaluation-execution', 'execution-one')
    evaluation_content = dict(deployment=deployment_ref, environment=environment,
        formal_activation=copy.deepcopy(formal), profile=profile_ref,
        dataset=ref('evaluation-dataset'), fixture=ref('evaluation-fixture'),
        evaluator=ref('evaluator-definition'), model=ref('model-revision'),
        prompt=ref('prompt-revision'), execution_coverage=[execution_ref])
    evaluation = v.s.make_subject('EvaluationSubjectRevision', 'evaluation-one', evaluation_content)
    qualification = v.projection('deployment_qualification', 'qualification-one', dict(
        deployment=deployment_ref, environment=environment,
        formal_activation=formal, outcome='passed'))
    profile = v.projection('evaluation_profile', 'profile-one', dict(
        deployment=deployment_ref, environment=environment,
        formal_activation=formal, profile=profile_ref))
    execution = v.projection('evaluation_execution', 'execution-one', dict(
        deployment=deployment_ref, environment=environment,
        formal_activation=formal, evaluation=v.s.subject_ref(evaluation),
        profile=profile['ref'], execution=execution_ref, evidence_usage='deployment'))
    return deployment, evaluation, qualification, profile, execution


class EnvironmentContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()

    def reject(self, model, envelope, code):
        before = model.snapshot()
        with self.assertRaises(v.Rejection) as caught:
            model.apply(envelope)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)

    def resign(self, model, envelope):
        envelope['request']['source_cut_digest'] = v.digest(envelope['source_cut'])
        if envelope['authorization'] is not None:
            envelope['authorization']['command'] = v.command(model.config, envelope['request'])

    def test_create_inspect_revoke_lifecycle(self):
        b = Builder()
        created = b.create()
        self.assertEqual(b.model.document(created['environment']), b.document)
        self.assertIsNotNone(created['publication'])
        inspected = b.inspect()
        self.assertEqual(inspected['status'], 'current')
        self.assertTrue(b.model.assessment(inspected['assessment'], created['environment'], b.model._now, []))
        revoked = b.apply('revoke')
        self.assertTrue(revoked['applied'])
        self.assertEqual(revoked['status'], 'invalid')
        self.assertEqual(b.inspect()['status'], 'invalid')
        for row in (created, inspected, revoked):
            assert_no_grants(self, row)

    def test_stale_inspection_receipt_requires_new_tick(self):
        b = Builder(); b.create()
        first = b.inspect()
        self.assertTrue(b.model.assessment(first['assessment'], b.model._environment, b.model._now, []))
        self.assertFalse(b.model.assessment(first['assessment'], b.model._environment, b.model._now + 1, []))
        second = b.inspect()
        self.assertNotEqual(first['assessment'], second['assessment'])
        with self.assertRaises(v.Rejection) as caught:
            b.model.assessment(first['assessment'], b.model._environment, b.model._now, [])
        self.assertEqual(caught.exception.code, 'assessment-current')
        self.assertTrue(b.model.assessment(second['assessment'], b.model._environment, b.model._now, []))

    def test_replace_is_immutable_successor_and_old_environment_is_not_current(self):
        b = Builder(); first = b.create(); old = first['environment']
        replacement = b.environment('2', expires_at=1200)
        second = b.apply('replace', document=replacement)
        self.assertTrue(second['applied'])
        self.assertEqual(second['environment']['revision'], '2')
        self.assertEqual(b.model.document(old), b.document)
        self.assertEqual(b.model.document(second['environment']), replacement)
        old_cut = b.envelope('inspect', data=dict(environment=old, inputs=[]))
        self.assertEqual(b.model.apply(old_cut)['status'], 'invalid')
        self.assertEqual(b.inspect()['status'], 'current')

    def test_expected_absence_and_predecessor_are_exact(self):
        b = Builder(); b.create()
        self.reject(b.model, b.envelope('create', document=b.environment('2')), 'expected-absence')
        self.reject(b.model, b.envelope('replace', document=b.environment('3')), 'environment-successor')
        e = b.envelope('replace', document=b.environment('2'))
        e['request']['expected'] = None
        self.reject(b.model, e, 'expected-current')
        self.assertTrue(b.apply('replace', document=b.environment('2'))['applied'])

    def test_denied_create_does_not_reserve_identity_and_can_recover(self):
        b = Builder()
        denied = b.apply(outcome='deny')
        self.assertFalse(denied['applied'])
        self.assertIsNone(denied['environment'])
        self.assertIsNone(denied['publication'])
        self.assertEqual(denied['status'], 'invalid')
        self.assertTrue(b.create()['applied'])

    def test_unknown_authorization_does_not_publish(self):
        b = Builder()
        for authorization, outcome in ((False, 'permit'), (True, 'unknown')):
            result = b.apply(authorization=authorization, outcome=outcome)
            self.assertFalse(result['applied'])
            self.assertIsNone(result['publication'])
            self.assertIsNone(result['environment'])
            self.assertEqual(result['status'], 'unresolved')
        self.assertTrue(b.create()['applied'])

    def test_revocation_requires_current_and_authorization(self):
        b = Builder(); b.create()
        denied = b.apply('revoke', outcome='deny')
        self.assertFalse(denied['applied'])
        self.assertEqual(b.inspect()['status'], 'current')
        self.assertTrue(b.apply('revoke')['applied'])
        self.reject(b.model, b.envelope('revoke'), 'revoke-current')
        self.assertTrue(b.apply('replace', document=b.environment('2'))['applied'])

    def test_exact_replay_payload_conflict_and_cas(self):
        b = Builder(); e = b.envelope()
        first = b.model.apply(e)
        before = b.model.snapshot()
        self.assertEqual(b.model.apply(copy.deepcopy(e)), first)
        self.assertEqual(b.model.snapshot(), before)
        changed = copy.deepcopy(e); changed['request']['now'] += 1
        self.reject(b.model, changed, 'idempotency-payload-conflict')
        stale = b.envelope('replace', document=b.environment('2'))
        stale['request']['expected'] = None
        self.reject(b.model, stale, 'expected-current')
        b.apply('replace', document=b.environment('2'))
        replaced = b.model.snapshot()
        self.assertEqual(b.model.apply(e), first)
        self.assertEqual(b.model.snapshot(), replaced)
        self.assertEqual(b.model._environment['revision'], '2')

    def test_crash_before_and_after_commit_are_atomic_and_replayable(self):
        b = Builder(); e = b.envelope(); before = b.model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.model.apply(e, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(b.model.snapshot(), before)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.model.apply(e, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        committed = b.model.snapshot()
        self.assertEqual(b.model.apply(e)['head'], committed['_head'])
        self.assertEqual(b.model.snapshot(), committed)
        restored = v.Model(b.config, b.model.history())
        self.assertEqual(restored.snapshot(), committed)

    def test_detached_views_and_owned_state_tamper(self):
        b = Builder(); created = b.create()
        b.model.document(created['environment'])['content']['facts'].clear()
        b.model.history().clear()
        b.model.resolve(created['head'])['disposition'] = 'revoked'
        self.assertEqual(b.inspect()['status'], 'current')
        b.model._revoked = True
        with self.assertRaises(v.Rejection) as caught:
            b.model.snapshot()
        self.assertEqual(caught.exception.code, 'owned-state-integrity')

    def test_wrong_issuer_actor_scope_and_purpose_reject_without_commit(self):
        for field, value, code in (
            ('issuer', 'wrong.owner', 'schema'),
            ('actor', dict(scope('p3'), kind='tenant_principal'), 'request-binding'),
            ('scope', scope('p3'), 'request-binding'),
            ('purpose', ref('assessment-purpose', 'another'), 'request-binding'),
        ):
            with self.subTest(field=field):
                b = Builder(); e = b.envelope(); e['request'][field] = value
                self.reject(b.model, e, code)

    def test_document_wrong_identity_scope_and_content_are_closed(self):
        b = Builder()
        for change, code in (
            (lambda d: d['identity'].update(id='other-environment'), 'environment-context'),
            (lambda d: d['content'].update(scope=scope('p3')), 'environment-context'),
            (lambda d: d['identity'].update(owner='wrong.owner'), 'schema'),
            (lambda d: d.update(kind='WrongEnvironment'), 'schema'),
            (lambda d: d['content'].update(secret='not-allowed'), 'schema'),
            (lambda d: d['content']['facts'].pop('lineage'), 'schema'),
            (lambda d: d['content']['facts']['build'].update(secret='hidden'), 'schema'),
        ):
            with self.subTest(code=code):
                d = copy.deepcopy(b.document); change(d)
                e = b.envelope(); e['request']['data']['document'] = d
                self.reject(b.model, e, code)

    def test_explicit_gaps_and_narrow_not_applicable(self):
        b = Builder()
        facts = copy.deepcopy(b.document['content']['facts'])
        facts['network'] = dict(state='unavailable', reason=ref('environment-gap-reason', 'no-network'))
        facts['configuration'] = dict(state='not-applicable', reason=ref('environment-absence-rule', 'no-config'))
        facts['activation'] = dict(state='not-applicable', reason=ref('environment-absence-rule', 'no-activation'))
        b.document = b.environment(facts=facts)
        self.assertTrue(b.create()['applied'])
        self.assertEqual(b.inspect()['status'], 'unresolved')
        bad = copy.deepcopy(facts)
        bad['network'] = dict(state='not-applicable', reason=ref('environment-absence-rule', 'no-network'))
        other = Builder(); e = other.envelope(); e['request']['data']['document']['content']['facts'] = bad
        self.reject(other.model, e, 'schema')

    def test_source_closure_issuer_and_digest_binding(self):
        b = Builder()
        for edit, code in (
            (lambda e: e['source_cut']['rows'].pop(), 'source-closure'),
            (lambda e: e['source_cut']['rows'][0].update(issuer='wrong.owner'), 'source-issuer'),
            (lambda e: e['request'].update(source_cut_digest=ref('clock-interface')['digest']), 'request-source-cut'),
        ):
            with self.subTest(code=code):
                e = b.envelope(); edit(e)
                if code != 'request-source-cut':self.resign(b.model, e)
                self.reject(b.model, e, code)

    def test_source_missing_unknown_revoked_and_expired_are_not_current(self):
        for state, expected in (('missing', 'unresolved'), ('unknown', 'unresolved'), ('revoked', 'invalid')):
            with self.subTest(state=state):
                b = Builder(); b.create()
                result = b.inspect(cut_state=state)
                self.assertEqual(result['status'], expected)
                self.assertFalse(b.model.assessment(result['assessment'], b.model._environment, b.model._now, []))
        b = Builder(); b.create()
        expired = b.inspect(cut_expires=1)
        self.assertEqual(expired['status'], 'unresolved')
        self.assertEqual(b.inspect()['status'], 'current')
        hint = b.envelope('inspect', cut_state='unknown')
        hint['source_cut']['rows'][0]['current'] = copy.deepcopy(hint['source_cut']['rows'][0]['required'])
        hint['source_cut']['rows'] = v.ordered(hint['source_cut']['rows'])
        self.resign(b.model, hint)
        self.reject(b.model, hint, 'source-state-shape')

    def test_source_observation_must_match_execution_time(self):
        b = Builder(); b.create()
        result = b.inspect(cut_observed=b.model._now)
        self.assertEqual(result['status'], 'unresolved')
        self.assertFalse(b.model.assessment(result['assessment'], b.model._environment, b.model._now, []))
        self.assertEqual(b.inspect()['status'], 'current')

    def test_source_serial_equivocation_and_rollback(self):
        b = Builder(); b.create()
        first = b.inspect()
        e = b.envelope('inspect', cut_serial=2, cut_state='revoked')
        self.reject(b.model, e, 'source-disposition-equivocation')
        b.inspect()
        result = b.inspect(cut_serial=1)
        self.assertEqual(result['status'], 'unresolved')
        self.assertFalse(b.model.assessment(result['assessment'], b.model._environment, b.model._now, []))
        future = b.envelope('inspect', cut_serial=1)
        old = future['source_cut']['rows'][0]['required']
        future['source_cut']['rows'][0]['current'] = ref(old['kind'], old['id'], '99', old['owner'])
        future['source_cut']['rows'] = v.ordered(future['source_cut']['rows'])
        self.resign(b.model, future)
        self.assertEqual(b.model.apply(future)['status'], 'unresolved')
        self.assertEqual(b.inspect()['status'], 'current')

    def test_authorization_command_owner_expiry_and_equivocation(self):
        b = Builder()
        for change, code in (
            (lambda e: e['authorization'].update(command=ref('clock-interface')['digest']), 'authorization-command'),
            (lambda e: e['authorization']['source'].update(id='other-owner'), 'authorization-owner'),
        ):
            e = b.envelope(); change(e)
            self.reject(b.model, e, code)
        self.assertFalse(b.apply(authorization_expires=1)['applied'])
        self.assertTrue(b.create()['applied'])
        e = b.envelope('revoke')
        e['authorization']['source'] = copy.deepcopy(b.model._auth_head)
        self.reject(b.model, e, 'authorization-equivocation')

    def test_unknown_and_denied_publication_do_not_poison_future_sources(self):
        for outcome, state in (('permit', 'unknown'), ('deny', 'current')):
            with self.subTest(outcome=outcome, state=state):
                b = Builder()
                e = b.envelope(outcome=outcome, cut_state=state)
                self.assertFalse(b.model.apply(e)['applied'])
                self.assertIsNone(b.model._environment)
                self.assertTrue(b.create()['applied'])
        b = Builder()
        e = b.envelope(outcome='deny')
        old = e['source_cut']['rows'][0]['required']
        e['source_cut']['rows'][0]['current'] = ref(old['kind'], old['id'], '99', old['owner'])
        e['source_cut']['rows'] = v.ordered(e['source_cut']['rows'])
        self.resign(b.model, e)
        self.assertFalse(b.model.apply(e)['applied'])
        self.assertTrue(b.create()['applied'])

    def test_source_advanced_cut_invalidates_old_current_claim(self):
        b = Builder(); b.create()
        e = b.envelope('inspect')
        old = e['source_cut']['rows'][0]['required']
        e['source_cut']['rows'][0]['current'] = ref(old['kind'], old['id'], '2', old['owner'])
        e['source_cut']['rows'] = v.ordered(e['source_cut']['rows'])
        self.resign(b.model, e)
        self.assertEqual(b.model.apply(e)['status'], 'invalid')
        self.assertEqual(b.inspect()['status'], 'unresolved')

    def test_same_version_source_digest_rebind_is_rejected_atomically(self):
        b = Builder(); b.create()
        e = b.envelope('inspect')
        existing = e['source_cut']['rows'][0]['current']
        e['source_cut']['rows'][0]['current'] = dict(existing, digest=ref('clock-interface')['digest'])
        e['source_cut']['rows'] = v.ordered(e['source_cut']['rows'])
        self.resign(b.model, e)
        self.reject(b.model, e, 'reference-rebind')

    def test_expired_future_cut_does_not_poison_source_head(self):
        b = Builder(); b.create()
        e = b.envelope('inspect', cut_expires=1)
        old = e['source_cut']['rows'][0]['required']
        e['source_cut']['rows'][0]['current'] = ref(old['kind'], old['id'], '99', old['owner'])
        e['source_cut']['rows'] = v.ordered(e['source_cut']['rows'])
        self.resign(b.model, e)
        self.assertEqual(b.model.apply(e)['status'], 'unresolved')
        self.assertEqual(b.inspect()['status'], 'current')

    def test_restricted_test_exact_environment_and_implementation(self):
        b = Builder(); b.create()
        admission, execution = test_projections(b)
        result = b.inspect(v.projection_refs(admission, execution))
        matched = v.test_binding(b.model, result['assessment'], admission, execution, b.model._now)
        self.assertEqual(matched['binding_status'], 'matched')
        assert_no_grants(self, matched)
        wrong = copy.deepcopy(execution)
        wrong['payload']['implementation'] = ref('implementation-revision', 'other')
        wrong = v.projection('test_execution', 'wrong-execution', wrong['payload'])
        with self.assertRaises(v.Rejection) as caught:
            v.test_binding(b.model, result['assessment'], admission, wrong, b.model._now)
        self.assertEqual(caught.exception.code, 'test-implementation')
        wrong = copy.deepcopy(execution['payload'])
        wrong['environment'] = ref('environment-revision', 'different-environment', owner=v.OWNER)
        wrong = v.projection('test_execution', 'wrong-environment', wrong)
        with self.assertRaises(v.Rejection) as caught:
            v.test_binding(b.model, result['assessment'], admission, wrong, b.model._now)
        self.assertEqual(caught.exception.code, 'test-environment')

    def test_restricted_test_missing_inputs_and_revocation_remain_unresolved(self):
        b = Builder(); b.create(); admission, execution = test_projections(b)
        missing = b.inspect()
        with self.assertRaises(v.Rejection) as caught:
            v.test_binding(b.model, missing['assessment'], admission, execution, b.model._now)
        self.assertEqual(caught.exception.code, 'assessment-inputs')
        with_refs = b.inspect(v.projection_refs(admission, execution))
        b.apply('revoke')
        with self.assertRaises(v.Rejection) as caught:
            v.test_binding(b.model, with_refs['assessment'], admission, execution, b.model._now)
        self.assertEqual(caught.exception.code, 'assessment-current')

    def test_comparison_uses_two_distinct_environments_and_all_conditions(self):
        left = Builder('left-environment'); right = Builder('right-environment')
        left.create(); right.create()
        rows = comparison_inputs(left, right)
        requirements, comparison, la, le, ra, re, li, ri = rows
        outcome = v.compare_environments(left.model, right.model, li['assessment'], ri['assessment'],
            requirements, comparison, la, le, ra, re, left.model._now)
        self.assertEqual(outcome['comparison_status'], 'comparable')
        assert_no_grants(self, outcome)
        self.assertNotEqual(outcome['left_environment'], outcome['right_environment'])

    def test_comparison_cannot_omit_a_difference_or_required_condition(self):
        left = Builder('left-environment'); right = Builder('right-environment')
        left.create(); right.create()
        requirements, comparison, la, le, ra, re, li, ri = comparison_inputs(left, right)
        changed = copy.deepcopy(comparison['payload']); changed['differences'] = ['facts.platform']
        bad = v.projection('comparison', 'bad-difference', changed)
        with self.assertRaises(v.Rejection) as caught:
            v.compare_environments(left.model, right.model, li['assessment'], ri['assessment'],
                requirements, bad, la, le, ra, re, left.model._now)
        self.assertEqual(caught.exception.code, 'complete-environment-differences')
        changed = copy.deepcopy(comparison['payload']); changed['conditions'] = []
        bad = v.projection('comparison', 'missing-condition', changed)
        with self.assertRaises(v.Rejection) as caught:
            v.compare_environments(left.model, right.model, li['assessment'], ri['assessment'],
                requirements, bad, la, le, ra, re, left.model._now)
        self.assertEqual(caught.exception.code, 'required-comparison-closure')

    def test_comparison_unknown_incompatible_and_missing_evidence(self):
        for condition, independence, coverage, expected in (
            ('unknown', 'compatible', 'compatible', 'unresolved'),
            ('compatible', 'incompatible', 'compatible', 'incompatible'),
            ('compatible', 'compatible', 'unknown', 'unresolved'),
        ):
            with self.subTest(expected=expected):
                left = Builder('left-environment'); right = Builder('right-environment')
                left.create(); right.create()
                rq, comparison, la, le, ra, re, li, ri = comparison_inputs(left, right,
                    outcome=condition, independence=independence, failure_coverage=coverage)
                result = v.compare_environments(left.model, right.model, li['assessment'], ri['assessment'],
                    rq, comparison, la, le, ra, re, left.model._now)
                self.assertEqual(result['comparison_status'], expected)
        left = Builder('left-environment'); right = Builder('right-environment')
        left.create(); right.create()
        rq, comparison, la, le, ra, re, li, ri = comparison_inputs(left, right)
        right.inspect()
        with self.assertRaises(v.Rejection) as caught:
            v.compare_environments(left.model, right.model, li['assessment'], ri['assessment'],
                rq, comparison, la, le, ra, re, right.model._now)
        self.assertEqual(caught.exception.code, 'assessment-current')

    def test_deployment_and_evaluation_typed_subject_exact_binding(self):
        b = Builder('deployment-environment', usage='deployment')
        deployment, evaluation, qualification, profile, execution = deployment_inputs(b)
        b.create()
        result = b.inspect(v.projection_refs(qualification, profile, execution))
        matched = v.deployment_binding(b.model, result['assessment'], deployment, evaluation,
            qualification, profile, execution, b.model._now)
        self.assertEqual(matched['binding_status'], 'matched')
        assert_no_grants(self, matched)

    def test_deployment_requires_same_environment_activation_and_execution_coverage(self):
        b = Builder('deployment-environment', usage='deployment')
        deployment, evaluation, qualification, profile, execution = deployment_inputs(b)
        b.create(); result = b.inspect(v.projection_refs(qualification, profile, execution))
        for row, field, value, code in (
            ('qualification', 'environment', ref('environment-revision', 'other', owner=v.OWNER), 'deployment-environment-activation'),
            ('execution', 'evidence_usage', 'restricted-test', 'test-evidence-relabel'),
        ):
            with self.subTest(row=row):
                payload = copy.deepcopy((qualification if row == 'qualification' else execution)['payload'])
                payload[field] = value
                replacement = v.projection('deployment_qualification' if row == 'qualification' else 'evaluation_execution',
                    'wrong-' + row, payload)
                with self.assertRaises(v.Rejection) as caught:
                    v.deployment_binding(b.model, result['assessment'], deployment, evaluation,
                        replacement if row == 'qualification' else qualification,
                        profile, replacement if row == 'execution' else execution, b.model._now)
                self.assertEqual(caught.exception.code, code)
        payload = copy.deepcopy(execution['payload'])
        payload['execution'] = ref('evaluation-execution', 'uncovered')
        uncovered = v.projection('evaluation_execution', 'uncovered', payload)
        with self.assertRaises(v.Rejection) as caught:
            v.deployment_binding(b.model, result['assessment'], deployment, evaluation,
                qualification, profile, uncovered, b.model._now)
        self.assertEqual(caught.exception.code, 'evaluation-execution-coverage')
        altered = copy.deepcopy(evaluation['content'])
        altered['formal_activation'] = dict(ref=ref('formal-activation-set', 'other'), members=[])
        newer = v.s.make_subject('EvaluationSubjectRevision', 'evaluation-altered', altered)
        execution_payload = copy.deepcopy(execution['payload'])
        execution_payload['evaluation'] = v.s.subject_ref(newer)
        rebound = v.projection('evaluation_execution', 'rebound-evaluation', execution_payload)
        with self.assertRaises(v.Rejection) as caught:
            v.deployment_binding(b.model, result['assessment'], deployment, newer,
                qualification, profile, rebound, b.model._now)
        self.assertEqual(caught.exception.code, 'deployment-environment-activation')

    def test_comparison_records_real_content_difference_and_exact_digest(self):
        left = Builder('left-environment'); right = Builder('right-environment')
        facts = copy.deepcopy(right.document['content']['facts'])
        facts['platform']['references'] = [ref('platform-revision', 'platform-two')]
        right.document = right.environment(facts=facts)
        left.create(); right.create()
        rq, comparison, la, le, ra, re, li, ri = comparison_inputs(left, right)
        self.assertEqual(comparison['payload']['differences'], ['facts.platform'])
        result = v.compare_environments(left.model, right.model, li['assessment'], ri['assessment'],
            rq, comparison, la, le, ra, re, left.model._now)
        self.assertEqual(result['comparison_status'], 'comparable')
        altered = copy.deepcopy(comparison['payload'])
        altered['conditions'][0]['right_digest'] = ref('clock-interface')['digest']
        bad = v.projection('comparison', 'wrong-condition-digest', altered)
        with self.assertRaises(v.Rejection) as caught:
            v.compare_environments(left.model, right.model, li['assessment'], ri['assessment'],
                rq, bad, la, le, ra, re, left.model._now)
        self.assertEqual(caught.exception.code, 'condition-content')

    def test_environment_source_conflict_and_cross_slot_actual_ref(self):
        b = Builder()
        d = copy.deepcopy(b.document)
        source = copy.deepcopy(d['content']['facts']['platform']['references'][0])
        d['content']['facts']['platform']['references'].append(dict(source, digest=ref('clock-interface')['digest']))
        d['content']['facts']['platform']['references'] = v.ordered(d['content']['facts']['platform']['references'])
        with self.assertRaises(v.Rejection) as caught:
            v.environment_ref(d)
        self.assertEqual(caught.exception.code, 'environment-source-conflict')
        e = b.envelope()
        e['source_cut']['rows'][0]['current'] = ref('clock-interface', 'wrong-slot')
        e['source_cut']['rows'] = v.ordered(e['source_cut']['rows'])
        self.resign(b.model, e)
        self.reject(b.model, e, 'source-slot')

    def test_strict_encoding_numeric_types_and_closed_envelope(self):
        for edit, code in (
            (lambda e: e['request'].update(now=True), 'schema'),
            (lambda e: e['request'].update(now=1.0), 'integer-only'),
            (lambda e: e['request'].update(extra='secret'), 'schema'),
            (lambda e: e['source_cut']['rows'][0]['required'].update(revision='1\n'), 'schema'),
            (lambda e: e['source_cut']['rows'][0]['required'].update(digest=ref('clock-interface')['digest'] + '\n'), 'schema'),
            (lambda e: e['source_cut']['rows'][0].update(serial='1\n'), 'schema'),
        ):
            b = Builder(); e = b.envelope(); edit(e)
            self.reject(b.model, e, code)

    def test_bad_contract_inputs_and_lineage_are_not_accepted(self):
        b = Builder()
        bad = copy.deepcopy(b.config)
        bad['inputs']['contract_digest'] = ref('clock-interface')['digest']
        with self.assertRaises(v.Rejection) as caught:
            v.Model(bad)
        self.assertEqual(caught.exception.code, 'contract-inputs')
        bad = copy.deepcopy(b.config)
        bad['actor'] = dict(scope('p3'), kind='tenant_principal')
        with self.assertRaises(v.Rejection):
            v.Model(bad)

    def test_inspect_requires_exact_source_input_closure(self):
        b = Builder(); b.create()
        extra = ref('implementation-revision', 'consumer-input')
        result = b.inspect([extra])
        self.assertTrue(b.model.assessment(result['assessment'], b.model._environment, b.model._now, [extra]))
        with self.assertRaises(v.Rejection) as caught:
            b.model.assessment(result['assessment'], b.model._environment, b.model._now,
                               [ref('implementation-revision', 'unobserved')])
        self.assertEqual(caught.exception.code, 'assessment-inputs')
        e = b.envelope('inspect', extra=[extra])
        e['source_cut']['rows'].pop()
        self.resign(b.model, e)
        self.reject(b.model, e, 'source-closure')

    def test_bounded_distinct_source_slots(self):
        b = Builder(); d = copy.deepcopy(b.document)
        for field, kind in list(v.FACTS.items())[:9]:
            for index in range(3 if field == list(v.FACTS)[8] else 10):
                d['content']['facts'][field]['references'].append(ref(kind, field + '-extra-' + str(index)))
            d['content']['facts'][field]['references'] = v.ordered(d['content']['facts'][field]['references'])
        with self.assertRaises(v.Rejection) as caught:
            v.environment_ref(d)
        self.assertEqual(caught.exception.code, 'environment-source-limit')


CASES = [
    'test_create_inspect_revoke_lifecycle',
    'test_stale_inspection_receipt_requires_new_tick',
    'test_replace_is_immutable_successor_and_old_environment_is_not_current',
    'test_expected_absence_and_predecessor_are_exact',
    'test_denied_create_does_not_reserve_identity_and_can_recover',
    'test_unknown_authorization_does_not_publish',
    'test_revocation_requires_current_and_authorization',
    'test_exact_replay_payload_conflict_and_cas',
    'test_crash_before_and_after_commit_are_atomic_and_replayable',
    'test_detached_views_and_owned_state_tamper',
    'test_wrong_issuer_actor_scope_and_purpose_reject_without_commit',
    'test_document_wrong_identity_scope_and_content_are_closed',
    'test_explicit_gaps_and_narrow_not_applicable',
    'test_source_closure_issuer_and_digest_binding',
    'test_source_missing_unknown_revoked_and_expired_are_not_current',
    'test_source_observation_must_match_execution_time',
    'test_source_serial_equivocation_and_rollback',
    'test_authorization_command_owner_expiry_and_equivocation',
    'test_unknown_and_denied_publication_do_not_poison_future_sources',
    'test_source_advanced_cut_invalidates_old_current_claim',
    'test_same_version_source_digest_rebind_is_rejected_atomically',
    'test_expired_future_cut_does_not_poison_source_head',
    'test_restricted_test_exact_environment_and_implementation',
    'test_restricted_test_missing_inputs_and_revocation_remain_unresolved',
    'test_comparison_uses_two_distinct_environments_and_all_conditions',
    'test_comparison_cannot_omit_a_difference_or_required_condition',
    'test_comparison_unknown_incompatible_and_missing_evidence',
    'test_deployment_and_evaluation_typed_subject_exact_binding',
    'test_deployment_requires_same_environment_activation_and_execution_coverage',
    'test_comparison_records_real_content_difference_and_exact_digest',
    'test_environment_source_conflict_and_cross_slot_actual_ref',
    'test_strict_encoding_numeric_types_and_closed_envelope',
    'test_bad_contract_inputs_and_lineage_are_not_accepted',
    'test_inspect_requires_exact_source_input_closure',
    'test_bounded_distinct_source_slots',
]


def run_cases():
    manifest = v.common.read_json(v.ROOT / 'fixtures/cases.json')
    names = [row['id'] for row in manifest['cases']]
    if names != CASES or set(CASES) != {name for name in dir(EnvironmentContractTests) if name.startswith('test_')}:
        raise AssertionError('fixture-test-closure')
    result = []
    for name in names:
        case = EnvironmentContractTests(name)
        run = unittest.TestResult()
        case.run(run)
        if not run.wasSuccessful():
            raise AssertionError(name + ': ' + repr(run.errors + run.failures))
        result.append(name)
    return dict(scenarios=len(result), passed=result)
