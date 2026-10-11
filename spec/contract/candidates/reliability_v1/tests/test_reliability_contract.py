"""CT38 finite ReliabilityProfile contract tests; all evidence is protected fixture input."""
import copy
import sys
import unittest

import validate_reliability as v

c = v.c
SCHEMAS = v.Schemas()


def ref(kind, name, revision='1'):
    return dict(kind=kind, id=name, revision=revision, digest=c.digest([kind, name, revision]))


def lineage_scope():
    source = v.ROOT.parent / 'lineage_v1/fixtures/actors.json'
    lineage = c.common.read_json(source)['context']
    ident = lambda kind, name: ['ct02.fixture.' + kind, 'fixture.owner', name]
    scope = dict(kind='principal', business_application=ident('business_application', 'b1'),
                 client_application=ident('client_application', 'c1'),
                 tenant=ident('tenant', 't1'), principal=ident('principal', 'p1'))
    return lineage, scope


class Builder:
    def __init__(self, *, issue=True):
        lineage, scope = lineage_scope()
        self.config = dict(lineage=lineage, scope=scope, profile_id='candidate-one',
            subject={name: ref(kind, name + '-one') for name, kind in v.SUBJECT_KINDS.items()},
            clock=ref('clock', 'monotonic-one'), epoch='epoch-one',
            measurement_owner='protected-measurement-owner',
            source_owners=['protected-fact-owner', 'protected-recording-owner'])
        self.m = v.Model(self.config, schemas=SCHEMAS)
        self.seq = 0
        self.profile = self._profile()
        if issue: self.issue()

    def _profile(self):
        reqs = []
        for category in v.CATEGORIES:
            comparison = 'minimum' if category in ('availability','capacity','operability','fixture') else 'maximum'
            threshold = 1 if category in ('operability','fixture') else 10
            body = dict(category=category,
                definition=ref('measurement-definition', category + '-definition'),
                unit=ref('measurement-unit', category + '-unit'),
                comparison=comparison, threshold=threshold)
            reqs.append(c.record('reliability-obligation', category, body))
        return dict(scope=copy.deepcopy(self.config['scope']),
            subject=copy.deepcopy(self.config['subject']), inputs=v.contract_inputs(),
            policy=ref('reliability-policy','candidate-policy'),
            failure_model=ref('failure-model','candidate-failures'),
            availability_definition=ref('availability-definition','candidate-availability'),
            window=dict(clock=copy.deepcopy(self.config['clock']), epoch='epoch-one', start=0, end=10),
            valid_from=0, expires_at=50, state='active', requirements=v.ordered(reqs))

    def envelope(self, action, data, *, now=None, expected='current', issuer=v.OWNER, idempotency=None):
        self.seq += 1
        if now is None: now = max(self.m._now, data['window']['end'] if action == 'observe' else 1)
        request = dict(issuer=issuer, action=action,
            idempotency=idempotency or 'ct38-test-command-' + str(self.seq),
            expected=self.m._head if expected == 'current' else expected,
            now=now, data=copy.deepcopy(data))
        return dict(request=request, payload_digest=v.payload_digest(self.m.config_digest, request))

    def apply(self, action, data, **options):
        return self.m.apply(self.envelope(action, data, **options))

    def issue(self, profile=None, **options):
        if profile is None: profile = self.profile
        result = self.apply('issue_profile', dict(previous=self.m._profile, profile=profile), **options)
        self.profile = copy.deepcopy(profile)
        return result['output']

    def readings(self, *, missing=(), failed=(), unavailable=(), conflict=(), duplicate_value=(),
                 wrong_window=(), source_kind='source-fact', suffix=''):
        sources, measurements = [], []
        for row in self.profile['requirements']:
            category = row['payload']['category']
            if category in missing: continue
            target = row['payload']['threshold']
            passing = target if category in ('operability','fixture') else target
            if category in failed:
                passing = 0 if row['payload']['comparison'] == 'minimum' else target + 1
            values = ((passing, passing + 1) if category in conflict else
                      (passing, passing) if category in duplicate_value else (passing,))
            for index, value in enumerate(values):
                window = copy.deepcopy(self.profile['window'])
                if category in wrong_window: window['end'] = 9
                measurement = dict(profile=self.m._profile, requirement=row['ref'],
                    binding_digest=c.digest(self.profile), window=window,
                    status='unavailable' if category in unavailable else 'measured',
                    value=None if category in unavailable else value)
                name = category + '-' + str(index) + suffix
                support = c.record(source_kind, name + '-source',
                    dict(issuer=self.config['source_owners'][0], kind=source_kind,
                         measurement=measurement))
                reading = c.record('reliability-measurement', name + '-reading',
                    dict(issuer=self.config['measurement_owner'], measurement=measurement,
                         sources=[support['ref']]))
                sources.append(support); measurements.append(reading)
        return v.ordered(sources), v.ordered(measurements)

    def observe(self, *, sources=None, measurements=None, complete=True, **options):
        if sources is None and measurements is None:
            sources, measurements = self.readings()
        data = dict(previous=self.m._cut, profile=self.m._profile,
            binding_digest=c.digest(self.profile), window=copy.deepcopy(self.profile['window']),
            complete=complete, sources=sources, measurements=measurements)
        return self.apply('observe', data, **options)['output']

    def evaluate(self, **options):
        return self.apply('evaluate', dict(previous=self.m._evaluation,
            profile=self.m._profile, cut=self.m._cut), **options)['output']

    def query(self):
        return dict(profile=self.m._profile, evaluation=self.m._evaluation, cut=self.m._cut,
            scope=copy.deepcopy(self.profile['scope']), subject=copy.deepcopy(self.profile['subject']),
            inputs=copy.deepcopy(self.profile['inputs']), policy=copy.deepcopy(self.profile['policy']),
            failure_model=copy.deepcopy(self.profile['failure_model']),
            window=copy.deepcopy(self.profile['window']), now=self.m._now)


class ReliabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def rejected(self, builder, envelope, code=None):
        before = builder.m.snapshot()
        with self.assertRaises(v.Rejection) as error: builder.m.apply(envelope)
        if code: self.assertEqual(error.exception.code, code)
        self.assertEqual(builder.m.snapshot(), before)

    def ready(self):
        b = Builder(); b.observe(); b.evaluate(now=10)
        self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'], 'satisfied')
        return b

    def test_satisfied_exact_consumption_and_no_grants(self):
        b = self.ready(); result = b.m.consume(b.query())
        self.assertTrue(result['candidate_applicable'])
        self.assertEqual({k: result[k] for k in v.NO_GRANTS}, v.NO_GRANTS)
        self.assertTrue(b.m.status()['candidate_applicable'])

    def test_all_nine_obligation_categories_and_exact_fields(self):
        b = self.ready()
        p = b.m.resolve(b.m._profile)['profile']
        self.assertEqual({x['payload']['category'] for x in p['requirements']}, set(v.CATEGORIES))
        for field in ('scope','subject','inputs','policy','failure_model','availability_definition','window'):
            self.assertEqual(p[field], b.profile[field])
        self.assertEqual(len(p['requirements']), 9)

    def test_each_failed_target_is_not_satisfied(self):
        for category in v.CATEGORIES:
            with self.subTest(category=category):
                b = Builder(); sources, measurements = b.readings(failed={category})
                b.observe(sources=sources, measurements=measurements)
                b.evaluate(now=10)
                self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'], 'not_satisfied')
                self.assertFalse(b.m.status()['candidate_applicable'])

    def test_missing_measurement_unknown_precedes_failed_target(self):
        b = Builder(); s, m = b.readings(missing={'rpo'}, failed={'rto'})
        b.observe(sources=s, measurements=m); b.evaluate(now=10)
        self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'], 'unknown')
        self.assertFalse(b.m.status()['candidate_applicable'])

    def test_unavailable_conflict_and_incomplete_cut_are_unknown(self):
        for variation in ('unavailable','conflict','incomplete'):
            with self.subTest(variation=variation):
                b = Builder()
                if variation == 'incomplete': b.observe(complete=False)
                else:
                    s,m = b.readings(**{variation:{'rto'}})
                    b.observe(sources=s, measurements=m)
                b.evaluate(now=10)
                self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'], 'unknown')

    def test_wrong_measurement_window_is_unknown(self):
        b = Builder(); s,m = b.readings(wrong_window={'recovery'})
        b.observe(sources=s,measurements=m); b.evaluate(now=10)
        self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'], 'unknown')

    def test_before_window_end_is_unknown_then_current_evaluation_can_succeed(self):
        b = Builder(); prior=b.evaluate(now=9)
        self.assertEqual(b.m.resolve(prior)['outcome'],'unknown')
        b.observe(now=10)
        latest=b.evaluate(now=10)
        self.assertEqual(b.m.resolve(latest)['outcome'],'satisfied')
        self.assertNotEqual(prior,latest)

    def test_scope_and_each_subject_binding_must_match_exactly(self):
        b=self.ready()
        q=b.query(); q['scope']['principal'][-1]='p2'
        with self.assertRaises(v.Rejection): b.m.consume(q)
        for name,kind in v.SUBJECT_KINDS.items():
            with self.subTest(name=name):
                q=b.query(); q['subject'][name]=ref(kind,name+'-other')
                with self.assertRaises(v.Rejection): b.m.consume(q)

    def test_policy_failure_model_window_and_contract_binding_exact(self):
        b=self.ready()
        for name in ('policy','failure_model','window','inputs'):
            with self.subTest(name=name):
                q=b.query()
                if name=='window': q[name]['end']=9
                elif name=='inputs': q[name]['contract_digest']=c.digest('other')
                else: q[name]=ref(q[name]['kind'],'other')
                with self.assertRaises(v.Rejection): b.m.consume(q)

    def test_profile_issue_wrong_scope_binding_contract_and_kinds_reject(self):
        codes={'scope':'profile-subject-scope','region':'profile-subject-scope',
               'binding':'profile-subject-scope','contract':'exact-architecture-contract',
               'policy_kind':'profile-input-kind','failure_kind':'profile-input-kind',
               'availability_kind':'profile-input-kind'}
        for change in ('scope','region','binding','contract','policy_kind','failure_kind','availability_kind'):
            with self.subTest(change=change):
                b=Builder(issue=False); p=copy.deepcopy(b.profile)
                if change=='scope': p['scope']['principal'][-1]='p2'
                elif change in ('region','binding'):
                    p['subject'][change]=ref(v.SUBJECT_KINDS[change],change+'-other')
                elif change=='contract': p['inputs']['contract_digest']=c.digest('other')
                elif change.endswith('_kind'):
                    field={'policy_kind':'policy','failure_kind':'failure_model',
                           'availability_kind':'availability_definition'}[change]
                    p[field]['kind']='wrong-kind'
                self.rejected(b,b.envelope('issue_profile',dict(previous=None,profile=p)),codes[change])

    def test_missing_category_wrong_direction_and_binary_requirement_reject(self):
        codes={'missing':'schema','direction':'comparison-direction','threshold':'completion-threshold'}
        for kind in ('missing','direction','threshold'):
            with self.subTest(kind=kind):
                b=Builder(issue=False);p=copy.deepcopy(b.profile)
                if kind=='missing': p['requirements']=p['requirements'][:-1]
                else:
                    rows=copy.deepcopy(p['requirements'])
                    row=next(x for x in rows if x['payload']['category']=='fixture')
                    body=copy.deepcopy(row['payload'])
                    body['comparison' if kind=='direction' else 'threshold']='maximum' if kind=='direction' else 2
                    rows[rows.index(row)]=c.record('reliability-obligation',row['ref']['id'],body)
                    p['requirements']=v.ordered(rows)
                self.rejected(b,b.envelope('issue_profile',dict(previous=None,profile=p)),codes[kind])

    def test_profile_predecessor_global_head_and_writer_CAS(self):
        b=Builder(); p=copy.deepcopy(b.profile)
        self.rejected(b,b.envelope('issue_profile',dict(previous=None,profile=p)),'exact-predecessor')
        self.rejected(b,b.envelope('issue_profile',dict(previous=b.m._profile,profile=p),expected=None),'expected-current')
        self.rejected(b,b.envelope('issue_profile',dict(previous=b.m._profile,profile=p),issuer='intruder'),'reliability-writer')

    def test_profile_successor_invalidates_old_evaluation_and_revocation(self):
        b=self.ready(); old=b.query()
        b.issue()
        self.assertFalse(b.m.status()['candidate_applicable'])
        with self.assertRaises(v.Rejection): b.m.consume(old)
        p=copy.deepcopy(b.profile);p['state']='revoked';b.issue(p)
        b.observe(sources=[],measurements=[],complete=False)
        b.evaluate(now=10)
        self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'],'unknown')

    def test_expiry_or_late_clock_change_invalidates_positive(self):
        b=self.ready(); b.apply('advance',{},now=50)
        self.assertFalse(b.m.status()['candidate_applicable'])
        with self.assertRaises(v.Rejection): b.m.consume({**b.query(), 'now':10})

    def test_new_source_cut_invalidates_old_positive_and_re_evaluation(self):
        b=self.ready(); old=b.query()
        b.observe(sources=[],measurements=[],complete=False,now=11)
        self.assertFalse(b.m.status()['candidate_applicable'])
        with self.assertRaises(v.Rejection): b.m.consume(old)
        b.evaluate(now=11)
        self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'],'unknown')

    def test_source_cut_and_evaluation_predecessor_CAS(self):
        b=Builder(); b.observe(); s,m=b.readings()
        self.rejected(b,b.envelope('observe',dict(previous=None,profile=b.m._profile,
            binding_digest=c.digest(b.profile),window=b.profile['window'],complete=True,
            sources=s,measurements=m)),'exact-predecessor')
        b.evaluate(now=10)
        self.rejected(b,b.envelope('evaluate',dict(previous=None,profile=b.m._profile,cut=b.m._cut)),'exact-predecessor')

    def test_missing_source_wrong_source_kind_and_writer_reject(self):
        codes={'missing':'support-reference','kind':'schema','writer':'support-authority'}
        for kind in ('missing','kind','writer'):
            with self.subTest(kind=kind):
                b=Builder(); s,m=b.readings()
                if kind=='missing': s=s[1:]
                if kind=='kind':
                    body=copy.deepcopy(s[0]['payload']);body['kind']='telemetry'
                    s[0]=c.record(s[0]['ref']['kind'],s[0]['ref']['id'],body)
                if kind=='writer':
                    body=copy.deepcopy(s[0]['payload']);body['issuer']='telemetry'
                    s[0]=c.record(s[0]['ref']['kind'],s[0]['ref']['id'],body)
                self.rejected(b,b.envelope('observe',dict(previous=None,profile=b.m._profile,
                    binding_digest=c.digest(b.profile),window=b.profile['window'],
                    complete=True,sources=s,measurements=m)),codes[kind])

    def test_wrong_source_digest_and_measurement_payload_reject(self):
        for kind in ('digest','payload','rebound'):
            with self.subTest(kind=kind):
                b=Builder();s,m=b.readings()
                if kind=='digest':s[0]['ref']['digest']=c.digest('wrong')
                elif kind=='payload':s[0]['payload']['measurement']['value']=999
                else:
                    old=s[0]['ref'];body=copy.deepcopy(s[0]['payload'])
                    body['measurement']['value']=999
                    s[0]=c.record(old['kind'],old['id'],body)
                    for i,row in enumerate(m):
                        if old in row['payload']['sources']:
                            reading=copy.deepcopy(row['payload'])
                            reading['sources']=[s[0]['ref'] if x==old else x for x in reading['sources']]
                            m[i]=c.record(row['ref']['kind'],row['ref']['id'],reading)
                    s=v.ordered(s);m=v.ordered(m)
                self.rejected(b,b.envelope('observe',dict(previous=None,profile=b.m._profile,
                    binding_digest=c.digest(b.profile),window=b.profile['window'],
                    complete=True,sources=s,measurements=m)),
                    'support-measurement-binding' if kind=='rebound' else 'record-digest')

    def test_wrong_measurement_issuer_requirement_and_binding_reject(self):
        codes={'issuer':'measurement-authority','requirement':'measurement-requirement',
               'binding':'measurement-profile'}
        for kind in ('issuer','requirement','binding'):
            with self.subTest(kind=kind):
                b=Builder();s,m=b.readings()
                body=copy.deepcopy(m[0]['payload'])
                if kind=='issuer':body['issuer']='telemetry'
                if kind=='requirement':body['measurement']['requirement']=ref('reliability-obligation','other')
                if kind=='binding':body['measurement']['binding_digest']=c.digest('other')
                m[0]=c.record(m[0]['ref']['kind'],m[0]['ref']['id'],body)
                m=v.ordered(m)
                self.rejected(b,b.envelope('observe',dict(previous=None,profile=b.m._profile,
                    binding_digest=c.digest(b.profile),window=b.profile['window'],
                    complete=True,sources=s,measurements=m)),codes[kind])

    def test_telemetry_tf00_and_quality_are_not_source_authority(self):
        for bad in ('telemetry','tf00-report','model-quality'):
            with self.subTest(bad=bad):
                b=Builder();s,m=b.readings();body=copy.deepcopy(s[0]['payload']);body['kind']=bad
                s[0]=c.record(bad,s[0]['ref']['id'],body)
                self.rejected(b,b.envelope('observe',dict(previous=None,profile=b.m._profile,
                    binding_digest=c.digest(b.profile),window=b.profile['window'],
                    complete=True,sources=s,measurements=m)),'schema')

    def test_source_and_measurement_order_duplicate_and_orphan_reject(self):
        codes={'source-order':'source-order','measurement-order':'source-order',
               'duplicate':'duplicate-support','orphan':'unused-support'}
        for kind in ('source-order','measurement-order','duplicate','orphan'):
            with self.subTest(kind=kind):
                b=Builder();s,m=b.readings()
                if kind=='source-order':s.reverse()
                if kind=='measurement-order':m.reverse()
                if kind=='duplicate':s.insert(0,copy.deepcopy(s[0]))
                if kind=='orphan':m=m[1:]
                self.rejected(b,b.envelope('observe',dict(previous=None,profile=b.m._profile,
                    binding_digest=c.digest(b.profile),window=b.profile['window'],
                    complete=True,sources=s,measurements=m)),codes[kind])

    def test_governed_recording_source_can_support_candidate_measurement(self):
        b=Builder();s,m=b.readings(source_kind='runtime-recording')
        b.observe(sources=s,measurements=m);b.evaluate(now=10)
        self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'],'satisfied')

    def test_idempotent_replay_is_historical_only_and_payload_conflict_rejects(self):
        b=Builder();e=b.envelope('observe',dict(previous=None,profile=b.m._profile,
            binding_digest=c.digest(b.profile),window=b.profile['window'],
            complete=True,**dict(zip(('sources','measurements'),b.readings()))))
        first=b.m.apply(e);b.evaluate(now=10);before=b.m.snapshot()
        self.assertEqual(b.m.apply(e),first)
        self.assertEqual(b.m.snapshot(),before)
        changed=copy.deepcopy(e);changed['request']['now']=11
        changed['payload_digest']=v.payload_digest(b.m.config_digest,changed['request'])
        self.rejected(b,changed,'idempotency-conflict')

    def test_crash_before_and_after_commit(self):
        b=Builder(issue=False);e=b.envelope('issue_profile',dict(previous=None,profile=b.profile))
        with self.assertRaises(v.SimulatedCrash) as before:
            b.m.apply(e,fail_at='before_commit')
        self.assertFalse(before.exception.committed)
        self.assertIsNone(b.m._profile)
        with self.assertRaises(v.SimulatedCrash) as after:
            b.m.apply(e,fail_at='after_commit')
        self.assertTrue(after.exception.committed)
        committed=b.m.snapshot()
        b.m.apply(e)
        self.assertEqual(b.m.snapshot(),committed)

    def test_history_replay_and_mutable_return_are_detached(self):
        b=self.ready();history=b.m.history();restored=v.Model(b.config,history,SCHEMAS)
        self.assertEqual(restored.snapshot(),b.m.snapshot())
        history.clear();status=b.m.status();status['profile']['id']='corrupt'
        resolved=b.m.resolve(b.m._profile);resolved['profile']['state']='revoked'
        self.assertTrue(b.m.status()['candidate_applicable'])

    def test_owned_state_tampering_fails_closed(self):
        b=self.ready();b.m._evaluation['digest']=c.digest('forged')
        with self.assertRaises(v.Rejection) as error:b.m.status()
        self.assertEqual(error.exception.code,'owned-state-integrity')

    def test_multiple_current_head_or_bool_int_type_collision_fails_closed(self):
        for kind in ('head','bool'):
            with self.subTest(kind=kind):
                b=self.ready()
                if kind=='head': b.m._profile=ref('reliability-profile','other')
                else:b.m._now=True
                with self.assertRaises(v.Rejection):b.m.status()

    def test_strict_whole_string_schema_rejects_lf_suffix(self):
        b=Builder()
        sources,measurements=b.readings()
        observe=dict(previous=None,profile=b.m._profile,binding_digest=c.digest(b.profile),
                     window=b.profile['window'],complete=True,sources=sources,measurements=measurements)
        cases=(('ref',b.m._profile,('revision',)),
               ('ref',b.m._profile,('digest',)),
               ('inputs',b.profile['inputs'],('contract_digest',)),
               ('measurement',measurements[0]['payload']['measurement'],('binding_digest',)),
               ('observe',observe,('binding_digest',)),
               ('envelope',b.envelope('advance',{}),('payload_digest',)))
        for definition,control,path in cases:
            with self.subTest(definition=definition,path=path):
                SCHEMAS.check(control,definition)
                changed=copy.deepcopy(control);changed[path[0]]+='\n'
                with self.assertRaises(v.Rejection) as error:SCHEMAS.check(changed,definition)
                self.assertEqual(error.exception.code,'schema')

    def test_bad_numeric_type_and_window_domain_reject(self):
        codes={'bool':'schema','clock':'clock-domain','epoch':'clock-domain',
               'order':'measurement-window'}
        for kind in ('bool','clock','epoch','order'):
            with self.subTest(kind=kind):
                b=Builder(issue=False);p=copy.deepcopy(b.profile)
                if kind=='bool':p['valid_from']=True
                if kind=='clock':p['window']['clock']=ref('clock','other')
                if kind=='epoch':p['window']['epoch']='other'
                if kind=='order':p['window']['end']=0
                self.rejected(b,b.envelope('issue_profile',dict(previous=None,profile=p)),codes[kind])

    def test_future_measurement_window_rejected_before_commit(self):
        b=Builder();s,m=b.readings()
        data=dict(previous=None,profile=b.m._profile,binding_digest=c.digest(b.profile),
            window=b.profile['window'],complete=True,sources=s,measurements=m)
        self.rejected(b,b.envelope('observe',data,now=9),'measurement-from-future')

    def test_same_value_independent_observations_do_not_conflict(self):
        b=Builder();s,m=b.readings(duplicate_value={'rto'})
        b.observe(sources=s,measurements=m);b.evaluate(now=10)
        self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'],'satisfied')
        self.assertEqual(len(m),10)

    def test_profile_and_source_successors_need_new_current_evaluation(self):
        b=self.ready();original=b.query()
        b.issue(now=11)
        self.assertFalse(b.m.status()['candidate_applicable'])
        s,m=b.readings(suffix='-v2');b.observe(sources=s,measurements=m,now=11)
        b.evaluate(now=11);self.assertTrue(b.m.status()['candidate_applicable'])
        more_s,more_m=b.readings(suffix='-v3')
        b.observe(sources=v.ordered(s+more_s),measurements=v.ordered(m+more_m),now=12)
        self.assertFalse(b.m.status()['candidate_applicable'])
        b.evaluate(now=12);self.assertTrue(b.m.status()['candidate_applicable'])
        with self.assertRaises(v.Rejection):b.m.consume(original)

    def test_known_policy_input_cannot_roll_back(self):
        b=Builder();p=copy.deepcopy(b.profile)
        p['policy']=ref('reliability-policy','candidate-policy','2')
        b.issue(p)
        old=copy.deepcopy(p);old['policy']=ref('reliability-policy','candidate-policy','1')
        self.rejected(b,b.envelope('issue_profile',dict(previous=b.m._profile,profile=old)),
            'known-input-rollback')

    def test_same_input_slot_two_current_revisions_reject(self):
        b=Builder(issue=False);p=copy.deepcopy(b.profile)
        rows=copy.deepcopy(p['requirements'])
        first=rows[0]['payload']['unit']
        body=copy.deepcopy(rows[1]['payload'])
        body['unit']=ref('measurement-unit',first['id'],'2')
        rows[1]=c.record('reliability-obligation',rows[1]['ref']['id'],body)
        p['requirements']=v.ordered(rows)
        self.rejected(b,b.envelope('issue_profile',dict(previous=None,profile=p)),
            'multiply-current-input')

    def test_exact_sixty_four_command_limit(self):
        b=Builder()
        for i in range(63):b.apply('advance',{},now=1)
        self.assertEqual(len(b.m.history()),64)
        self.rejected(b,b.envelope('advance',{},now=1),'history-limit')

    def test_known_conflict_cannot_be_omitted_by_complete_successor(self):
        for complete in (True, False):
            with self.subTest(complete=complete):
                b=self.ready();old_s,old_m=b.readings()
                s,m=b.readings(failed={'rto'},suffix='-conflict')
                bad=next(row for row in m if row['payload']['measurement']['requirement']['id']=='rto')
                source=next(row for row in s if row['ref']==bad['payload']['sources'][0])
                b.observe(sources=v.ordered(old_s+[source]) if complete else [source],
                    measurements=v.ordered(old_m+[bad]) if complete else [bad],complete=complete)
                b.evaluate()
                self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'],'unknown')
                old_cut=dict(previous=b.m._cut,profile=b.m._profile,binding_digest=c.digest(b.profile),
                    window=b.profile['window'],complete=True,sources=old_s,measurements=old_m)
                self.rejected(b,b.envelope('observe',old_cut),'source-cut-omission')
                self.assertFalse(b.m.status()['candidate_applicable'])
                b.observe(sources=v.ordered(old_s+[source]),measurements=v.ordered(old_m+[bad]))
                b.evaluate()
                self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'],'unknown')

    def test_integral_floats_are_rejected_before_canonicalization(self):
        for field in ('now','expires_at','window','threshold'):
            with self.subTest(field=field):
                b=Builder(issue=False);p=copy.deepcopy(b.profile)
                if field=='expires_at':p['expires_at']=50.0
                if field=='window':p['window']['start']=0.0
                if field=='threshold':
                    row=p['requirements'][0];body=copy.deepcopy(row['payload'])
                    body['threshold']=float(body['threshold'])
                    p['requirements'][0]=c.record(row['ref']['kind'],row['ref']['id'],body)
                e=b.envelope('issue_profile',dict(previous=None,profile=p),now=1.0 if field=='now' else 1)
                self.rejected(b,e,'integer-only')

    def test_no_profile_or_no_cut_never_positive(self):
        b=Builder(issue=False)
        self.assertFalse(b.m.status()['candidate_applicable'])
        b.issue();b.evaluate(now=10)
        self.assertEqual(b.m.resolve(b.m._evaluation)['outcome'],'unknown')


def run_cases():
    cases=c.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    names=[row['test'] for row in cases]
    methods=sorted(name for name in dir(ReliabilityTests) if name.startswith('test_'))
    v.need(len(names)==len(set(names)) and sorted(names)==methods,'fixture-test-map')
    suite=unittest.TestSuite(ReliabilityTests(name) for name in names)
    result=unittest.TextTestRunner(stream=sys.stderr,verbosity=0).run(suite)
    v.need(result.wasSuccessful() and result.testsRun==len(cases),'fixture-failure')
    return dict(scenarios=len(cases),cases=names,fixture_conformant=True,**v.NO_GRANTS)
