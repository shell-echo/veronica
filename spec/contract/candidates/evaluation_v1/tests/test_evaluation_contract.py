"""CT48 finite post-freeze Evaluation oracle assertions."""
import copy
import unittest
from unittest.mock import patch

import validate_evaluation as v

c=v.c
ACTORS_SHA='921cc2a7d420c069b637e4a3dda39875357e3a09743c84d841ebf1040e80a437'


def ref(kind,name='one',revision='1'):
    return dict(kind=kind,id=name,revision=revision,digest=c.digest([kind,name,revision]))


def lineage_fixture():
    raw=v.launcher.checked(v.ROOT.parent/'lineage_v1/fixtures/actors.json',ACTORS_SHA)
    return v.common.parse_json(raw)['context']


def scope(name='p1'):
    business='b2' if name=='p3' else 'b1'
    application='c3' if name=='p3' else 'c1'
    tenant='t3' if name=='p3' else 't1'
    return dict(kind='principal',
        business_application=['ct02.fixture.business_application','fixture.owner',business],
        client_application=['ct02.fixture.client_application','fixture.owner',application],
        tenant=['ct02.fixture.tenant','fixture.owner',tenant],
        principal=['ct02.fixture.principal','fixture.owner',name])


class Builder:
    def __init__(self):
        self.config=dict(owner_id='evaluation-one',actor=dict(scope(),kind='tenant_principal'),
            scope=scope(),lineage=lineage_fixture(),policy=ref('evaluation-policy'),
            clock=ref('clock'),epoch='epoch-one',inputs=v.contract_inputs())
        self.model=v.Model(self.config)
        self.seq=0
        self.profile=self.profile_row()

    def profile_row(self,revision='1',**changes):
        bindings={key:ref(kind,'bound-'+key) for key,kind in v.BINDING_KINDS.items()}
        metrics=[]
        for group,component in v.METRIC_SLOTS:
            name=group+'-'+component;cost=group=='technical-cost'
            comparison='minimum' if group in ('quality','artifact') else 'maximum'
            metrics.append(dict(ref=ref('evaluation-metric',name),group=group,component=component,
                definition=ref('metric-definition',name),unit=ref('measurement-unit',name),
                source_authority=ref('input-authority',
                    'BP03R1-UsageAccounting' if cost else 'BP05-MetricOwner-'+group),
                source_kind='accounting-fact' if cost else 'owner-fact',
                comparison=comparison,threshold=80 if comparison=='minimum' else 20,
                uncertainty_max=2))
        seeds=[7,11]
        schedule=[dict(execution=ref('evaluation-execution',f'run-{revision}-{i}'),seed=seed)
                  for i,seed in enumerate(seeds)]
        payload=dict(scope=copy.deepcopy(self.config['scope']),inputs=copy.deepcopy(self.config['inputs']),
            bindings=bindings,metrics=metrics,seeds=seeds,repeat_count=2,schedule=schedule,
            valid_from=0,expires_at=1000)
        payload.update(changes)
        return c.record('evaluation-profile',self.config['owner_id'],payload,revision)

    def report_row(self,index=0,*,execution=None,measurements=None,execution_outcome='completed',
                   cleanup='complete',revision='1'):
        p=self.model._p();scheduled=p['schedule'][index]
        execution=copy.deepcopy(execution or scheduled['execution'])
        if measurements is None:
            measurements=[]
            for m in p['metrics']:
                name=execution['id']+'-'+m['ref']['id'];cost=m['group']=='technical-cost'
                measurements.append(dict(metric=copy.deepcopy(m['ref']),unit=copy.deepcopy(m['unit']),
                    source_authority=copy.deepcopy(m['source_authority']),source_kind=m['source_kind'],
                    source=ref('accounting-fact' if cost else 'evaluation-source-fact',name),
                    evidence=ref('measurement-evidence',name),
                    value=90 if m['comparison']=='minimum' else 10,
                    uncertainty=1,validity='verified'))
        payload=dict(profile=self.model._profile,execution=execution,seed=scheduled['seed'],
            bindings=copy.deepcopy(p['bindings']),measurements=copy.deepcopy(measurements),
            execution_outcome=execution_outcome,cleanup=cleanup)
        return c.record('evaluation-report',execution['id'],payload,revision)

    def envelope(self,action='publish',data=None,*,outcomes=None,omit=(),now=None,
                 source_revisions=None,expires=None,expected='current',idempotency=None):
        self.seq+=1
        if data is None:
            if action=='publish':
                data=dict(previous=self.model._profile,profile=copy.deepcopy(self.profile),
                    prior_applicability=None if self.model._profile is None else dict(
                        profile=self.model._profile,decision=self.model._decision,
                        outcome='unresolved',reason=ref('evaluation-change-reason')))
            elif action=='start':
                selected=next((s for s in self.model._p()['schedule']
                    if s['execution']['id'] not in self.model._starts),self.model._p()['schedule'][0])
                data=dict(profile=self.model._profile,execution=selected['execution'],
                    scheduled=selected['execution'],retry_of=None,reason=None)
            elif action=='finish':data=dict(report=self.report_row())
            elif action=='evaluate':data=dict(profile=self.model._profile)
            elif action=='consume':data=dict(profile=self.model._profile,decision=self.model._decision,
                deployment=self.model._p()['bindings']['deployment'],purpose='ProductionReadinessGate')
            else:raise AssertionError(action)
        q=dict(issuer=v.OWNER,actor=copy.deepcopy(self.config['actor']),
            scope=copy.deepcopy(self.config['scope']),policy=copy.deepcopy(self.config['policy']),
            clock=copy.deepcopy(self.config['clock']),epoch=self.config['epoch'],
            idempotency=idempotency or 'ct48-command-'+str(self.seq),
            expected=self.model._head if expected=='current' else expected,
            now=max(1,self.model._now+1) if now is None else now,
            action=action,data=copy.deepcopy(data))
        guards=[]
        for role in v.roles(action):
            if role in omit:continue
            head=self.model._guard_heads.get(role)
            old_source=self.model._sources.get(role)
            revision=(source_revisions or {}).get(role,int(old_source['revision'])+1 if old_source else 1)
            source=ref('protected-'+role,c.digest(['ct48.source',self.model.config_digest,role]),str(revision))
            payload=dict(role=role,issuer=v.OWNERS[role],source=source,previous=head,
                command=v.command(self.model.config_digest,q),outcome=(outcomes or {}).get(role,'permit'),
                observed_at=0,expires_at=(expires or {}).get(role,1000))
            guards.append(c.record('evaluation-input',c.digest(['ct48.guard',self.model.config_digest,role]),
                payload,str(int(head['revision'])+1 if head else 1)))
        return dict(request=q,guards=guards)

    def apply(self,action='publish',*,fail_at=None,**kwargs):
        return self.model.apply(self.envelope(action,**kwargs),fail_at=fail_at)

    def decision(self,result):return self.model.resolve(result['decision'])
    def publish(self):
        result=self.apply()
        assert self.decision(result)['published']
        return result
    def start(self,index=0):
        selected=self.model._p()['schedule'][index]
        data=dict(profile=self.model._profile,execution=selected['execution'],
            scheduled=selected['execution'],retry_of=None,reason=None)
        result=self.apply('start',data=data)
        assert self.decision(result)['started']
        return result
    def finish(self,index=0,**kwargs):
        return self.apply('finish',data=dict(report=self.report_row(index,**kwargs)))
    def retry(self,index=0,name='retry-one'):
        scheduled=self.model._p()['schedule'][index]['execution']
        execution=ref('evaluation-execution',name)
        data=dict(profile=self.model._profile,execution=execution,scheduled=scheduled,
            retry_of=scheduled,reason=ref('execution-retry-reason',name))
        result=self.apply('start',data=data)
        assert self.decision(result)['started']
        return execution
    def complete(self):
        self.publish()
        for index in range(2):self.start(index);self.finish(index)
        assessed=self.apply('evaluate')
        consumed=self.apply('consume')
        return assessed,consumed


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):v.check_source()

    def reject(self,b,e,code=None):
        before=b.model.snapshot();history=b.model.history();original=copy.deepcopy(e)
        with self.assertRaises(v.Rejection) as caught:b.model.apply(e)
        if code is not None:self.assertEqual(caught.exception.code,code)
        self.assertEqual(b.model.snapshot(),before)
        self.assertEqual(b.model.history(),history)
        self.assertEqual(e,original)

    def test_profile_freezes_fourteen_distinct_metrics_and_two_seeds(self):
        b=Builder();result=b.publish();self.assertTrue(b.decision(result)['published'])
        p=b.model.resolve(b.model._profile,'evaluation-profile')
        self.assertEqual([(m['group'],m['component']) for m in p['metrics']],list(v.METRIC_SLOTS))
        self.assertEqual(p['seeds'],[7,11]);self.assertEqual(p['repeat_count'],2)
        self.assertEqual([x['seed'] for x in p['schedule']],[7,11])
        self.assertEqual(len({m['ref']['id'] for m in p['metrics']}),14)
        self.assertEqual([m['source_kind'] for m in p['metrics'] if m['group']=='technical-cost'],
                         ['accounting-fact']*3)

    def test_two_complete_runs_yield_conditional_satisfaction_without_grants(self):
        b=Builder();assessed,consumed=b.complete()
        decision=b.model.resolve(b.model._decision,'evaluation-decision')
        self.assertEqual(decision['outcome'],'satisfied')
        self.assertEqual([x['outcome'] for x in decision['runs']],['satisfied']*2)
        self.assertEqual(len(decision['metrics']),14)
        self.assertTrue(all(x['outcome']=='satisfied' for x in decision['metrics']))
        self.assertTrue(b.decision(consumed)['decision_current'])
        self.assertTrue(b.decision(consumed)['conditional_satisfaction'])
        reports=[b.model._reports[s['execution']['id']]['ref'] for s in b.model._p()['schedule']]
        self.assertEqual([r['report'] for r in decision['runs']],reports)
        for metric in decision['metrics']:
            self.assertEqual([s['report'] for s in metric['executions']],reports)
            self.assertEqual([s['outcome'] for s in metric['executions']],['satisfied']*2)
        for k in ('measurements','value','uncertainty','source','evidence','raw_data'):
            self.assertNotIn(k,decision)
            self.assertNotIn(k,consumed)
        self.assertEqual(b.decision(consumed)['runs'],decision['runs'])
        for surface in (assessed,consumed,decision,b.model.status()):
            self.assertTrue(all(surface[k] is False for k in v.NO_GRANTS))

    def test_publish_missing_or_refused_guard_retains_no_profile(self):
        for change in (dict(omit=('authorization',)),dict(outcomes={'classification':'deny'})):
            with self.subTest(change=change):
                b=Builder();d=b.decision(b.apply(**change))
                self.assertFalse(d['published']);self.assertIsNone(b.model.status()['profile'])
                self.assertEqual(b.model._bindings.get(c.key(b.profile['ref'])),None)
                self.assertTrue(b.decision(b.publish())['published'])

    def test_guard_unknown_precedes_refusal_and_stage_roles(self):
        b=Builder();d=b.decision(b.apply(outcomes={'authorization':'deny','classification':'unknown'}))
        self.assertFalse(d['published']);self.assertEqual(d['guards']['classification'],'unknown')
        self.assertEqual(d['guards']['authorization'],'deny')
        b.publish();b.start()
        missing=b.report_row();e=b.envelope('finish',dict(report=missing),omit=('evidence',),outcomes={'authorization':'deny'})
        outcome=b.decision(b.model.apply(e))
        self.assertEqual(outcome['outcome'],'unresolved')
        self.assertEqual(outcome['guards']['evidence'],'unknown')
        self.assertEqual(b.model._reports[missing['payload']['execution']['id']]['outcome'],'unresolved')

    def test_publish_does_not_require_future_measurement_evidence(self):
        b=Builder();e=b.envelope(omit=('evidence','cleanup'))
        self.assertEqual([g['payload']['role'] for g in e['guards']],list(v.roles('publish')))
        self.assertTrue(b.decision(b.model.apply(e))['published'])
        start=b.envelope('start',omit=('evidence',))
        self.assertTrue(b.decision(b.model.apply(start))['started'])

    def test_profile_metric_coverage_order_and_accounting_owner(self):
        for mutate,code in (
            (lambda p:p['metrics'].pop(),'schema'),
            (lambda p:p['metrics'].reverse(),'metric-coverage'),
            (lambda p:p['metrics'].__setitem__(1,copy.deepcopy(p['metrics'][0])),'metric-coverage'),
            (lambda p:p['metrics'][9].update(source_kind='owner-fact'),'accounting-source'),
            (lambda p:p['metrics'][9].update(source_authority=ref('input-authority','BP05-MetricOwner')),'accounting-source'),
            (lambda p:p['metrics'][0].update(source_kind='accounting-fact'),'metric-source-kind')):
            with self.subTest(code=code,mutate=str(mutate)):
                b=Builder();p=copy.deepcopy(b.profile['payload']);mutate(p)
                e=b.envelope(data=dict(previous=None,profile=c.record('evaluation-profile',b.config['owner_id'],p),prior_applicability=None))
                self.reject(b,e,code)

    def test_frozen_schedule_and_identity_rejects_reordering_or_reuse(self):
        for mutate,code in (
            (lambda p:p['schedule'].reverse(),'frozen-sampling'),
            (lambda p:p['schedule'][1].update(seed=7),'frozen-sampling'),
            (lambda p:p['schedule'][1].update(execution=p['schedule'][0]['execution']),'fresh-execution-identities'),
            (lambda p:p['schedule'][0].update(execution=ref('evaluation-execution',p['bindings']['scenario']['id'])),'execution-identity')):
            with self.subTest(code=code):
                b=Builder();p=copy.deepcopy(b.profile['payload']);mutate(p)
                row=c.record('evaluation-profile',b.config['owner_id'],p)
                self.reject(b,b.envelope(data=dict(previous=None,profile=row,prior_applicability=None)),code)

    def test_report_unit_source_and_cost_fact_must_match_profile(self):
        for edit,code in (
            (lambda r:r['measurements'][0].update(unit=ref('measurement-unit','wrong')),'measurement-source-unit'),
            (lambda r:r['measurements'][0].update(source_authority=ref('input-authority','wrong')),'measurement-source-unit'),
            (lambda r:r['measurements'][0].update(source=ref('accounting-fact','wrong')),'measurement-source-kind'),
            (lambda r:r['measurements'][9].update(source=ref('evaluation-source-fact','wrong')),'measurement-source-kind'),
            (lambda r:r['measurements'].reverse(),'measurement-order-duplicate')):
            with self.subTest(code=code):
                b=Builder();b.publish();b.start();p=copy.deepcopy(b.report_row()['payload']);edit(p)
                row=c.record('evaluation-report',p['execution']['id'],p)
                self.reject(b,b.envelope('finish',dict(report=row)),code)

    def test_missing_or_invalid_metric_is_unresolved_without_whole_vector_telemetry(self):
        for edit in (lambda p:p['measurements'].pop(),
                     lambda p:p['measurements'][0].update(validity='unknown',value=None,uncertainty=None),
                     lambda p:p['measurements'][0].update(validity='invalid')):
            with self.subTest(edit=str(edit)):
                b=Builder();b.publish();b.start();p=copy.deepcopy(b.report_row()['payload']);edit(p)
                row=c.record('evaluation-report',p['execution']['id'],p)
                self.assertEqual(b.decision(b.apply('finish',data=dict(report=row)))['outcome'],'unresolved')
                d=b.decision(b.apply('evaluate'))
                self.assertEqual(d['outcome'],'unresolved')
                self.assertEqual(d['metrics'][0]['outcome'],'unresolved')
                self.assertEqual(d['metrics'][1]['executions'][0]['outcome'],'satisfied')

    def test_single_metric_failure_and_execution_failure_are_preserved(self):
        for edit in (lambda p:p['measurements'][0].update(value=0),
                     lambda p:p.update(execution_outcome='failed')):
            with self.subTest(edit=str(edit)):
                b=Builder();b.publish()
                for index in range(2):
                    b.start(index);p=copy.deepcopy(b.report_row(index)['payload'])
                    if index==0:edit(p)
                    row=c.record('evaluation-report',p['execution']['id'],p)
                    b.apply('finish',data=dict(report=row))
                d=b.decision(b.apply('evaluate'))
                self.assertEqual(d['outcome'],'not-satisfied')
                self.assertEqual(d['runs'][0]['outcome'],'not-satisfied')
                self.assertEqual(d['runs'][1]['outcome'],'satisfied')

    def test_uncertainty_and_cleanup_can_block_even_high_scores(self):
        for edit,expected in (
            (lambda p:p['measurements'][0].update(uncertainty=3),'not-satisfied'),
            (lambda p:p.update(cleanup='unknown'),'unresolved'),
            (lambda p:p.update(cleanup='incomplete'),'unresolved')):
            with self.subTest(expected=expected):
                b=Builder();b.publish();b.start();p=copy.deepcopy(b.report_row()['payload']);edit(p)
                row=c.record('evaluation-report',p['execution']['id'],p)
                self.assertEqual(b.decision(b.apply('finish',data=dict(report=row)))['outcome'],expected)

    def test_pending_second_run_and_unfinished_retry_do_not_disappear(self):
        b=Builder();b.publish();b.start(0);b.finish(0)
        self.assertEqual(b.decision(b.apply('evaluate'))['outcome'],'unresolved')
        self.assertEqual(b.decision(b.apply('consume'))['outcome'],'unresolved')
        b.start(1);b.finish(1)
        self.assertEqual(b.decision(b.apply('evaluate'))['outcome'],'satisfied')
        b.retry()
        d=b.decision(b.apply('consume'))
        self.assertFalse(d['decision_current']);self.assertFalse(d['conditional_satisfaction'])
        self.assertEqual(b.decision(b.apply('evaluate'))['runs'][2]['outcome'],'unresolved')

    def test_failed_first_run_cannot_be_hidden_by_successful_retry(self):
        b=Builder();b.publish();b.start(0)
        p=copy.deepcopy(b.report_row()['payload']);p['measurements'][0]['value']=0
        b.apply('finish',data=dict(report=c.record('evaluation-report',p['execution']['id'],p)))
        b.start(1);b.finish(1)
        self.assertEqual(b.decision(b.apply('evaluate'))['outcome'],'not-satisfied')
        retry=b.retry(name='new-run-after-failure')
        b.apply('finish',data=dict(report=b.report_row(0,execution=retry)))
        d=b.decision(b.apply('evaluate'))
        self.assertEqual(d['outcome'],'not-satisfied')
        self.assertEqual([r['outcome'] for r in d['runs']],['not-satisfied','satisfied','satisfied'])
        self.assertEqual(len(d['metrics'][0]['executions']),3)

    def test_unknown_cleanup_blocks_next_start_and_successor(self):
        b=Builder();b.publish();b.start(0);b.finish(0,cleanup='unknown')
        self.assertFalse(b.decision(b.apply('start',data=dict(
            profile=b.model._profile,execution=b.model._p()['schedule'][1]['execution'],
            scheduled=b.model._p()['schedule'][1]['execution'],retry_of=None,reason=None)))['started'])
        p=copy.deepcopy(b.profile_row('2')['payload']);p['bindings']['prompt']=ref('prompt-revision','changed')
        data=dict(previous=b.model._profile,profile=c.record('evaluation-profile',b.config['owner_id'],p,'2'),
            prior_applicability=dict(profile=b.model._profile,decision=None,outcome='unresolved',
                reason=ref('evaluation-change-reason','unknown-cleanup')))
        self.assertFalse(b.decision(b.apply(data=data))['published'])
        self.assertEqual(b.model._reports[b.model._p()['schedule'][0]['execution']['id']]['cleanup'],'unknown')

    def test_profile_successor_requires_change_prior_and_fresh_executions(self):
        b=Builder();_,consumed=b.complete();old=b.model._profile;old_decision=b.model._decision
        p=copy.deepcopy(b.profile_row('2').get('payload'))
        p['bindings']['prompt']=ref('prompt-revision','prompt-v2')
        successor=c.record('evaluation-profile',b.config['owner_id'],p,'2')
        prior=dict(profile=old,decision=old_decision,outcome='not-applicable',reason=ref('evaluation-change-reason','prompt-changed'))
        data=dict(previous=old,profile=successor,prior_applicability=prior)
        outcome=b.decision(b.apply(data=data))
        self.assertTrue(outcome['published']);self.assertIsNone(b.model.status()['decision'])
        self.assertNotEqual(b.model._p()['schedule'][0]['execution'],b.model.resolve(old,'evaluation-profile')['schedule'][0]['execution'])
        self.assertEqual(b.decision(b.apply('evaluate'))['outcome'],'unresolved')
        self.reject(b,b.envelope('consume',dict(profile=b.model._profile,decision=old_decision,
            deployment=b.model._p()['bindings']['deployment'],purpose='ProductionReadinessGate')),'decision-current')
        self.assertTrue(b.decision(consumed)['conditional_satisfaction'])

    def test_profile_successor_rejects_schedule_only_change_and_old_ids(self):
        b=Builder();b.publish();old=b.model._profile
        for edit,code in (
            (lambda p:None,'profile-change-required'),
            (lambda p:p.update(schedule=copy.deepcopy(b.model._p()['schedule'])),'fresh-execution-identities')):
            with self.subTest(code=code):
                p=copy.deepcopy(b.profile_row('2')['payload']);edit(p)
                data=dict(previous=old,profile=c.record('evaluation-profile',b.config['owner_id'],p,'2'),
                    prior_applicability=dict(profile=old,decision=None,outcome='unresolved',reason=ref('evaluation-change-reason')))
                self.reject(b,b.envelope(data=data),code)

    def test_accepted_prior_reason_is_immutable(self):
        b=Builder();b.publish();old=b.model._profile
        p=copy.deepcopy(b.profile_row('2')['payload'])
        p['bindings']['prompt']=ref('prompt-revision','prompt-v2')
        r2=c.record('evaluation-profile',b.config['owner_id'],p,'2')
        reason=ref('evaluation-change-reason','reason-one')
        data=dict(previous=old,profile=r2,prior_applicability=dict(
            profile=old,decision=None,outcome='unresolved',reason=reason))
        self.assertTrue(b.decision(b.apply(data=data))['published'])
        p3=copy.deepcopy(b.profile_row('3')['payload'])
        p3['bindings']['prompt']=ref('prompt-revision','prompt-v3')
        altered=copy.deepcopy(reason);altered['digest']=c.digest(['different-reason-payload'])
        data3=dict(previous=b.model._profile,profile=c.record('evaluation-profile',b.config['owner_id'],p3,'3'),
            prior_applicability=dict(profile=b.model._profile,decision=None,
                outcome='unresolved',reason=altered))
        self.reject(b,b.envelope(data=data3),'reference-rebind')

    def test_denied_prior_reason_does_not_reserve_its_identity(self):
        b=Builder();b.publish();old=b.model._profile
        p=copy.deepcopy(b.profile_row('2')['payload'])
        p['bindings']['prompt']=ref('prompt-revision','prompt-v2')
        row=c.record('evaluation-profile',b.config['owner_id'],p,'2')
        reason=ref('evaluation-change-reason','reason-denied')
        data=dict(previous=old,profile=row,prior_applicability=dict(
            profile=old,decision=None,outcome='unresolved',reason=reason))
        self.assertFalse(b.decision(b.apply(data=data,outcomes={'authorization':'deny'}))['published'])
        self.assertNotIn(c.key(reason),b.model._bindings)
        alternate=copy.deepcopy(reason);alternate['digest']=c.digest(['new-accepted-reason'])
        data['prior_applicability']['reason']=alternate
        self.assertTrue(b.decision(b.apply(data=data))['published'])
        self.assertEqual(b.model._bindings[c.key(alternate)],alternate['digest'])

    def test_consumption_is_only_production_readiness_purpose(self):
        b=Builder();b.complete()
        for purpose in ('KernelFreezeGate','ModuleAdmissionGate','ProductionApproval'):
            with self.subTest(purpose=purpose):
                data=dict(profile=b.model._profile,decision=b.model._decision,
                    deployment=b.model._p()['bindings']['deployment'],purpose=purpose)
                self.reject(b,b.envelope('consume',data),'consumption-purpose')

    def test_current_guard_expiry_and_refusal_invalidate_historical_satisfaction(self):
        for change in (dict(omit=('evidence',)),dict(outcomes={'authorization':'deny'}),
                       dict(expires={'evidence':1})):
            with self.subTest(change=change):
                b=Builder();b.complete();d=b.decision(b.apply('consume',**change))
                self.assertEqual(d['outcome'],'unresolved');self.assertFalse(d['decision_current'])
                self.assertFalse(d['conditional_satisfaction'])
                self.assertEqual(b.model.resolve(b.model._decision)['outcome'],'satisfied')

    def test_guard_source_highwater_and_equivocation(self):
        b=Builder();b.publish()
        self.reject(b,b.envelope('evaluate',source_revisions={'authorization':1}),'source-equivocation')
        b.apply('evaluate',source_revisions={'authorization':3})
        stale=b.decision(b.apply('evaluate',source_revisions={'authorization':2}))
        self.assertEqual(stale['guards']['authorization'],'unknown')
        self.assertEqual(stale['outcome'],'unresolved')
        self.assertEqual(b.model._sources['authorization']['revision'],'3')

    def test_actor_scope_guard_owner_and_command_binding(self):
        for change,code in (
            (lambda e:e['request'].update(scope=scope('p3')),'request-context'),
            (lambda e:e['request'].update(actor=dict(scope('p3'),kind='tenant_principal')),'request-context'),
            (lambda e:e['request'].update(issuer='BP03-Authorization'),'schema'),
            (lambda e:e['guards'][0].update(payload=dict(e['guards'][0]['payload'],issuer='wrong')),'guard-owner-binding'),
            (lambda e:e['request'].update(now=e['request']['now']+1),'guard-owner-binding')):
            with self.subTest(code=code):
                b=Builder();e=b.envelope();change(e);self.reject(b,e,code)

    def test_report_start_binding_digest_and_immutability(self):
        for edit,code in (
            (lambda r:r['payload'].update(seed=999),'report-start-binding'),
            (lambda r:r['payload']['bindings'].update(model=ref('model-revision','not-frozen')),'report-inputs')):
            with self.subTest(code=code):
                b=Builder();b.publish();b.start();p=copy.deepcopy(b.report_row()['payload']);edit(dict(payload=p))
                row=c.record('evaluation-report',p['execution']['id'],p)
                self.reject(b,b.envelope('finish',dict(report=row)),code)
        b=Builder();b.publish();b.start();row=b.report_row();bad=copy.deepcopy(row)
        bad['ref']['digest']=c.digest(['false-report-digest'])
        self.reject(b,b.envelope('finish',dict(report=bad)),'record-digest')
        b.apply('finish',data=dict(report=row))
        self.reject(b,b.envelope('finish',dict(report=row)),'immutable-report')

    def test_profile_expiry_prevents_new_start_and_current_consumption(self):
        b=Builder();b.profile=b.profile_row(expires_at=2)
        b.publish()
        d=b.decision(b.apply('start'))
        self.assertFalse(d['started'])
        self.assertEqual(b.decision(b.apply('evaluate'))['outcome'],'unresolved')
        self.assertFalse(b.decision(b.apply('consume'))['decision_current'])

    def test_expected_head_idempotency_and_crash_are_atomic(self):
        b=Builder();e=b.envelope();old=b.model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught:b.model.apply(e,fail_at='before_commit')
        self.assertFalse(caught.exception.committed);self.assertEqual(b.model.snapshot(),old)
        with self.assertRaises(v.SimulatedCrash) as caught:b.model.apply(e,fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        head=b.model.status()['profile'];history=b.model.history()
        self.assertEqual(b.model.apply(e),b.model._replays[e['request']['idempotency']]['result'])
        self.assertEqual(b.model.history(),history);self.assertEqual(b.model.status()['profile'],head)
        altered=copy.deepcopy(e);altered['request']['now']+=1
        self.reject(b,altered,'idempotency-conflict')
        stale=b.envelope('evaluate',expected=None)
        self.reject(b,stale,'current-clock')

    def test_detached_outputs_owned_state_and_history_tamper(self):
        b=Builder();b.publish();head=b.model._profile
        view=b.model.status();view['profile']['id']='tampered'
        snapshot=b.model.snapshot();snapshot['_profile']['id']='tampered'
        history=b.model.history();history[0]['request']['data']['profile']['ref']['id']='tampered'
        self.assertEqual(b.model.status()['profile'],head)
        self.assertEqual(b.model.resolve(head,'evaluation-profile')['scope'],b.config['scope'])
        b.model._profile['id']='tampered'
        with self.assertRaises(v.Rejection) as caught:b.model.status()
        self.assertEqual(caught.exception.code,'owned-state-integrity')

    def test_closed_schema_rejects_float_bool_lf_and_raw_export_payload(self):
        for edit in (lambda e:e['request'].update(now=1.0),
                     lambda e:e['request'].update(now=True),
                     lambda e:e['request'].update(idempotency='bad\n'),
                     lambda e:e['request']['data']['profile']['payload'].update(raw_data='secret'),
                     lambda e:e['request']['data']['profile']['payload']['metrics'][0].update(threshold=1.5)):
            with self.subTest(edit=str(edit)):
                b=Builder();e=b.envelope();edit(e);self.reject(b,e)

    def test_contract_inputs_catalog_and_no_export_action(self):
        b=Builder();self.assertEqual(b.config['inputs'],v.contract_inputs())
        self.assertIn('classification',v.BINDING_KINDS)
        self.assertIn('export',v.BINDING_KINDS)
        self.assertEqual(v.BINDING_KINDS['classification'],'data-classification-cut')
        self.assertEqual(v.BINDING_KINDS['export'],'export-eligibility-decision')
        self.assertNotIn('export',('publish','start','finish','evaluate','consume'))
        b.publish();self.assertFalse(b.model.status()['export_authorized'])


CASES={name[5:].replace('_','-'):name for name in vars(EvaluationTests)
       if name.startswith('test_')}


def run_cases():
    expected=v.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    assert expected==list(CASES)
    tests=EvaluationTests()
    for method in CASES.values():getattr(tests,method)()
    return dict(cases=len(CASES),**v.NO_GRANTS)
