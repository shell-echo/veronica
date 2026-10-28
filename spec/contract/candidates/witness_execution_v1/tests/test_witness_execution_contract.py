"""CT47 finite Witness execution assertions over real CT46 proof bytes."""
import copy
import sys
import unittest

import validate_witness_execution as w

v=w.v
c=w.c
CT46_HELPER_SHA='e3a16e30cd26a831cbd2b0e42830c95e0ba6aafab44fba1d79f7860198695945'
sys.modules['validate_witness_applicability']=v
up=w.launcher.load_checked('_ct47_pinned_ct46_test_helper',
    w.UP/'tests/test_witness_applicability_contract.py',CT46_HELPER_SHA)


def ref(kind,name='one',revision='1'):
    return dict(kind=kind,id=name,revision=revision,digest=c.digest([kind,name,revision]))


def actual_applicability(owner_id='applicability-one'):
    """Return an actual CT46 scenario, assessment, and fresh consume receipt."""
    scenario=up.Builder()
    assert scenario.decision(scenario.apply())['usable']
    scenario_proof=scenario.proof()
    applicability=up.Builder('applicability')
    if owner_id!=applicability.config['owner_id']:
        applicability.config['owner_id']=owner_id
        applicability.model=v.Model(applicability.config)
    assessed=applicability.apply('evaluate',proof=scenario_proof,now=2)
    assert applicability.decision(assessed)['mapping_complete']
    scenario_proof=scenario.proof()
    receipt=applicability.apply('consume',proof=scenario_proof,now=3)
    assert applicability.decision(receipt)['mapping_complete']
    proof=dict(config=copy.deepcopy(applicability.config),
               history=applicability.model.history(),receipt=receipt['decision'])
    return proof,copy.deepcopy(scenario.scenario['payload'])


class Builder:
    def __init__(self,proof,scenario,*,mode='deterministic',roles=('real-thin','real-thin'),
                 engines=('engine-a','engine-b')):
        self.proof=copy.deepcopy(proof)
        self.scenario=copy.deepcopy(scenario)
        a=proof['config']
        self.config=dict(owner_id='witness-execution-owner',actor=copy.deepcopy(a['actor']),
            scope=copy.deepcopy(a['scope']),lineage=copy.deepcopy(a['lineage']),
            policy=ref('witness-execution-policy'),clock=copy.deepcopy(a['clock']),
            epoch=a['epoch'],inputs=w.contract_inputs())
        self.model=w.Model(self.config)
        self.seq=0
        self.plan=self.plan_row(mode,roles,engines)

    def plan_row(self,mode,roles,engines):
        assessment=self.proof['history'][-1]['request']['data']['assessment']
        consumer=ref('normalized-consumer','fixed-consumer')
        implementations=[]
        for i in range(2):
            name='impl-'+str(i)
            implementations.append(dict(ref=ref('witness-implementation',name),role=roles[i],
                source=ref('implementation-source',name),build=ref('implementation-build',name),
                dependencies=ref('implementation-dependencies',name),
                engine=ref('authoritative-engine',engines[i]),state_model=ref('state-model',name),
                transport=ref('transport-model',name),lifetime=ref('lifetime-model',name),
                adapter=ref('adapter-mapping',name),failure=ref('independent-failure-evidence',name),
                work=ref('actual-work-evidence',name),consumer=consumer,
                contract=copy.deepcopy(self.config['inputs']),environment=assessment['environment']))
        schedule=[]
        for i,implementation in enumerate(implementations):
            for repetition,seed in enumerate(self.scenario['sampling']['seeds']):
                schedule.append(dict(execution=ref('witness-execution',f'execution-{i}-{repetition}'),
                    implementation=implementation['ref'],repetition=repetition,seed=seed))
        payload=dict(scenario=assessment['scenario'],mapping=self.proof['history'][-1]['request']['data']['mapping'],
            subject=assessment['subject'],environment=assessment['environment'],
            fixture=self.scenario['fixture'],consumer=consumer,contract=copy.deepcopy(self.config['inputs']),
            evaluator=self.scenario['evaluator'],ordering=self.scenario['ordering'],
            fault_schedule=self.scenario['sampling']['fault_schedule'],implementations=implementations,
            schedule=schedule,measurement=dict(mode=mode,profile=ref('witness-measurement-policy'),
                minimum=0,maximum=10,uncertainty_max=2))
        return c.record('witness-execution-plan',self.config['owner_id'],payload)

    def report_row(self,index=0,*,execution=None,branches=None,replacement=None,cleanup='complete',
                   uncertainty=0,revision='1'):
        p=self.plan['payload'];selected=p['schedule'][index]
        execution=copy.deepcopy(execution or selected['execution'])
        if branches is None:
            branches=[]
            for coverage in self.scenario['coverage']:
                for design in coverage['branches']:
                    observed=[]
                    for i,item in enumerate(design['observations']):
                        observed.append(dict(item,fact=ref('observed-owner-fact',design['ref']['id']+'-'+str(i))))
                    branches.append(dict(branch=copy.deepcopy(design['ref']),owner=copy.deepcopy(coverage['owner']),
                        outcome=copy.deepcopy(design['expected']),
                        absence=None if design['mode']=='positive' else True,
                        validity='verified',observations=observed,measurement=1))
        if replacement is None:
            replacement=[dict(case=case,verdict='passed',evidence=ref('replacement-observation',case))
                         for case in w.CASES]
        payload=dict(execution=execution,plan=self.model._plan,
            scenario=p['scenario'],subject=p['subject'],implementation=selected['implementation'],
            environment=p['environment'],fixture=p['fixture'],seed=selected['seed'],
            evaluator=p['evaluator'],fault_schedule=p['fault_schedule'],
            branches=copy.deepcopy(branches),replacement=copy.deepcopy(replacement),
            cleanup=cleanup,uncertainty=uncertainty)
        return c.record('witness-execution-report',execution['id'],payload,revision)

    def envelope(self,action='publish',data=None,*,proof='current',outcomes=None,omit=(),now=None,
                 source_revisions=None,expires=None,expected='current',idempotency=None):
        self.seq+=1
        if proof=='current':proof=self.proof
        if data is None:
            if action=='publish':data=dict(plan=self.plan)
            elif action=='start':
                selected=next((x for x in self.plan['payload']['schedule']
                    if x['execution']['id'] not in self.model._starts),self.plan['payload']['schedule'][0])
                data=dict(execution=selected['execution'],scheduled=selected['execution'],
                    retry_of=None,reason=None)
            elif action=='finish':data=dict(report=self.report_row())
            elif action=='evaluate':data=dict(plan=self.model._plan)
            elif action=='consume':data=dict(plan=self.model._plan,result=self.model._result)
            else:raise AssertionError(action)
        q=dict(issuer='BP05-WitnessExecution',actor=copy.deepcopy(self.config['actor']),
            scope=copy.deepcopy(self.config['scope']),policy=copy.deepcopy(self.config['policy']),
            clock=copy.deepcopy(self.config['clock']),epoch=self.config['epoch'],
            idempotency=idempotency or 'ct47-command-'+str(self.seq),
            expected=self.model._head if expected=='current' else expected,
            now=self.proof['history'][-1]['request']['now'] if now is None else now,
            action=action,data=copy.deepcopy(data),proof_cut=w.proof_cut(proof))
        guards=[]
        for role in w.roles(action):
            if role in omit:continue
            old=self.model._guard_heads.get(role);source_old=self.model._sources.get(role)
            revision=(source_revisions or {}).get(role,int(source_old['revision'])+1 if source_old else 1)
            source=ref('protected-'+role,c.digest(['ct47.source',self.model.config_digest,role]),str(revision))
            g=dict(role=role,issuer=w.OWNERS[role],source=source,previous=old,
                command=w.command(self.model.config_digest,q),outcome=(outcomes or {}).get(role,'permit'),
                observed_at=0,expires_at=(expires or {}).get(role,1000))
            guards.append(c.record('witness-execution-input',
                c.digest(['ct47.guard',self.model.config_digest,role]),g,
                str(int(old['revision'])+1 if old else 1)))
        return dict(request=q,guards=guards,applicability=copy.deepcopy(proof))

    def apply(self,action='publish',*,fail_at=None,**kwargs):
        return self.model.apply(self.envelope(action,**kwargs),fail_at=fail_at)

    def decision(self,result):return self.model.resolve(result['decision'])
    def replan(self,payload):
        self.plan=c.record('witness-execution-plan',self.config['owner_id'],copy.deepcopy(payload))
    def refresh_proof(self):
        nested=self.proof['history'][-1]['scenario']
        scenario=up.Builder()
        scenario.config=copy.deepcopy(nested['config'])
        scenario.model=v.Model(scenario.config,nested['history'])
        scenario.seq=len(nested['history'])
        nested=scenario.proof()
        app=up.Builder('applicability')
        app.config=copy.deepcopy(self.proof['config'])
        app.model=v.Model(app.config,self.proof['history'])
        app.seq=len(self.proof['history'])
        receipt=app.apply('consume',proof=nested,now=nested['history'][-1]['request']['now'])
        assert app.decision(receipt)['mapping_complete']
        self.proof=dict(config=copy.deepcopy(app.config),history=app.model.history(),
                        receipt=receipt['decision'])
        return copy.deepcopy(self.proof)
    def publish(self):
        result=self.apply()
        assert self.decision(result)['published']
        return result
    def start(self,index=0):
        selected=self.plan['payload']['schedule'][index]
        data=dict(execution=selected['execution'],scheduled=selected['execution'],retry_of=None,reason=None)
        result=self.apply('start',data=data)
        assert self.decision(result)['started']
        return result
    def finish(self,index=0,**changes):
        result=self.apply('finish',data=dict(report=self.report_row(index,**changes)))
        return result
    def complete(self):
        self.publish()
        for index in range(4):
            self.start(index);self.finish(index)
        assessed=self.apply('evaluate')
        consumed=self.apply('consume')
        return assessed,consumed


class WitnessExecutionTests(unittest.TestCase):
    _frozen=None

    @classmethod
    def setUpClass(cls):w.check_source()

    def builder(self,**kwargs):
        if type(self)._frozen is None:type(self)._frozen=actual_applicability()
        proof,scenario=copy.deepcopy(type(self)._frozen)
        return Builder(proof,scenario,**kwargs)

    def reject(self,b,e,code=None):
        before=b.model.snapshot();historical=b.model.history();original=copy.deepcopy(e)
        with self.assertRaises(w.Rejection) as caught:b.model.apply(e)
        if code is not None:self.assertEqual(caught.exception.code,code)
        self.assertEqual(b.model.snapshot(),before)
        self.assertEqual(b.model.history(),historical)
        self.assertEqual(e,original)

    def test_actual_ct46_receipt_publishes_frozen_pair_and_schedule(self):
        b=self.builder();result=b.publish();decision=b.decision(result)
        self.assertTrue(decision['published']);self.assertEqual(b.model._plan,b.plan['ref'])
        plan=b.model.resolve(b.model._plan,'witness-execution-plan')
        self.assertEqual([x['repetition'] for x in plan['schedule']],[0,1,0,1])
        self.assertEqual([x['seed'] for x in plan['schedule']],[7,11,7,11])
        self.assertEqual([x['role'] for x in plan['implementations']],['real-thin']*2)

    def test_complete_first_run_reports_all_branches_without_grant(self):
        b=self.builder();b.publish();b.start();result=b.finish()
        decision=b.decision(result)
        self.assertEqual(decision['verdict'],'passed')
        self.assertEqual(len(decision['branches']),31)
        self.assertEqual({x['verdict'] for x in decision['branches']},{'passed'})
        self.assertEqual(len(b.model._reports),1)
        for surface in (result,b.model.status()):
            self.assertTrue(all(surface[k] is False for k in w.NO_GRANTS))

    def test_full_fixed_schedule_and_current_consumption(self):
        b=self.builder();assessed,consumed=b.complete()
        result=b.model.resolve(b.model._result,'witness-result')
        self.assertEqual(result['verdict'],'passed')
        self.assertEqual(result['independence'],'passed')
        self.assertEqual(result['counted'],2)
        self.assertEqual(len(result['executions']),4)
        self.assertEqual([x['verdict'] for x in result['executions']],['passed']*4)
        self.assertEqual(len(result['retained_reports']),4)
        self.assertEqual(result['extension_members'],[])
        self.assertEqual(b.decision(consumed)['result_current'],True)
        self.assertEqual(b.decision(consumed)['verdict'],'passed')
        for surface in (assessed,consumed,result,b.decision(consumed),b.model.status()):
            self.assertTrue(all(surface[k] is False for k in w.NO_GRANTS))

    def test_no_proof_or_denied_publish_cannot_create_plan(self):
        for options in ({'proof':None},{'outcomes':{'authorization':'deny'}}):
            with self.subTest(options=options):
                b=self.builder();result=b.apply(**options)
                self.assertFalse(b.decision(result)['published'])
                self.assertIsNone(b.model.status()['plan'])
                self.assertTrue(b.decision(b.apply())['published'])

    def test_plan_fixed_consumer_contract_and_environment(self):
        changes=(('fixed-consumer',lambda p:p['implementations'][0].update(
            consumer=ref('normalized-consumer','other'))),
            ('fixed-consumer',lambda p:p['implementations'][1].update(
                contract=dict(p['contract'],contract_revision='other'))),
            ('common-environment-profile',lambda p:p['implementations'][1].update(
                environment=ref('environment-revision','other'))))
        for code,change in changes:
            with self.subTest(code=code,change=str(change)):
                b=self.builder();payload=copy.deepcopy(b.plan['payload']);change(payload);b.replan(payload)
                self.reject(b,b.envelope(),code)

    def test_scenario_fixture_evaluator_order_and_fault_schedule_are_exact(self):
        for field,kind in (('fixture','witness-fixture'),('evaluator','evaluator-definition'),
                           ('ordering','ordering-definition'),('fault_schedule','fault-schedule')):
            with self.subTest(field=field):
                b=self.builder();payload=copy.deepcopy(b.plan['payload'])
                payload[field]=ref(kind,'other');b.replan(payload)
                self.reject(b,b.envelope(),'scenario-plan-binding' if field!='fault_schedule' else 'fault-schedule')

    def test_frozen_schedule_omission_order_seed_and_execution_identity(self):
        for change,code in (
            (lambda p:p['schedule'].pop(),'complete-frozen-schedule'),
            (lambda p:p['schedule'].reverse(),'complete-frozen-schedule'),
            (lambda p:p['schedule'][0].update(seed=8),'complete-frozen-schedule'),
            (lambda p:p['schedule'][1].update(execution=p['schedule'][0]['execution']),'execution-identity')):
            with self.subTest(code=code):
                b=self.builder();payload=copy.deepcopy(b.plan['payload']);change(payload);b.replan(payload)
                self.reject(b,b.envelope(),code)

    def test_reference_probe_mock_replay_wrapper_and_shared_engine_do_not_count_twice(self):
        for role in ('reference','probe','mock','replay','wrapper'):
            with self.subTest(role=role):
                b=self.builder(roles=('real-thin',role));b.publish()
                result=b.decision(b.apply('evaluate'))
                self.assertEqual(result['independence'],'failed')
                self.assertEqual(result['counted'],0)
        b=self.builder(engines=('shared','shared'));b.publish()
        result=b.decision(b.apply('evaluate'))
        self.assertEqual(result['independence'],'failed')
        self.assertEqual(result['counted'],0)

    def test_independence_unknown_cannot_count_even_two_real_thin_roles(self):
        b=self.builder();b.publish()
        result=b.decision(b.apply('evaluate',outcomes={'independence':'unknown'}))
        self.assertEqual(result['independence'],'unresolved')
        self.assertEqual(result['counted'],0)

    def test_missing_observation_preserves_unresolved_branch_and_report(self):
        b=self.builder();b.publish();b.start()
        row=b.report_row();row['payload']['branches'][0]['observations'].pop()
        row=c.record('witness-execution-report',row['ref']['id'],row['payload'])
        result=b.decision(b.apply('finish',data=dict(report=row)))
        self.assertEqual(result['branches'][0]['verdict'],'unresolved')
        self.assertEqual(result['verdict'],'unresolved')
        self.assertEqual(len(b.model._reports),1)

    def test_negative_absence_must_be_observed_true(self):
        for absence,expected in ((None,'unresolved'),(False,'failed')):
            with self.subTest(absence=absence):
                b=self.builder();b.publish();b.start()
                row=b.report_row();row['payload']['branches'][1]['absence']=absence
                row=c.record('witness-execution-report',row['ref']['id'],row['payload'])
                decision=b.decision(b.apply('finish',data=dict(report=row)))
                self.assertEqual(decision['branches'][1]['verdict'],expected)
                self.assertEqual(decision['verdict'],expected)

    def test_allowed_negative_unresolved_needs_complete_observation_and_absence(self):
        b=self.builder();b.publish();b.start()
        row=b.report_row();design=b.scenario['coverage'][0]['branches'][1]
        row['payload']['branches'][1]['outcome']=design['allowed_unresolved'][0]
        row=c.record('witness-execution-report',row['ref']['id'],row['payload'])
        decision=b.decision(b.apply('finish',data=dict(report=row)))
        self.assertEqual(decision['branches'][1]['verdict'],'passed')
        self.assertEqual(decision['verdict'],'passed')

    def test_branch_invalidity_and_missing_branch_do_not_look_complete(self):
        for change in (lambda p:p['branches'][0].update(validity='invalid'),
                       lambda p:p['branches'].pop(0)):
            b=self.builder();b.publish();b.start()
            row=b.report_row();change(row['payload'])
            row=c.record('witness-execution-report',row['ref']['id'],row['payload'])
            decision=b.decision(b.apply('finish',data=dict(report=row)))
            self.assertEqual(decision['verdict'],'unresolved')
            self.assertIn('unresolved',[x['verdict'] for x in decision['branches']])

    def test_branch_owner_source_and_order_are_not_interchangeable(self):
        for change,code in (
            (lambda p:p['branches'][0].update(owner=ref('source-owner-declaration','other')),'branch-owner'),
            (lambda p:p['branches'][0]['observations'][0].update(
                source=ref('owner-observation-source','other')),'observation-boundary'),
            (lambda p:p['branches'].reverse(),'branch-order-duplicate'),
            (lambda p:p['branches'].insert(0,copy.deepcopy(p['branches'][0])),'branch-order-duplicate')):
            with self.subTest(code=code):
                b=self.builder();b.publish();b.start()
                row=b.report_row();change(row['payload'])
                row=c.record('witness-execution-report',row['ref']['id'],row['payload'])
                self.reject(b,b.envelope('finish',data=dict(report=row)),code)

    def test_report_execution_plan_and_seed_are_bound_to_start(self):
        for field,value,code in (
            ('implementation',ref('witness-implementation','impl-1'),'execution-start-binding'),
            ('seed',11,'execution-start-binding'),
            ('scenario',ref('witness-scenario','other'),'execution-inputs'),
            ('plan',ref('witness-execution-plan','other'),'execution-start-binding')):
            with self.subTest(field=field):
                b=self.builder();b.publish();b.start()
                row=b.report_row();row['payload'][field]=value
                row=c.record('witness-execution-report',row['ref']['id'],row['payload'])
                self.reject(b,b.envelope('finish',data=dict(report=row)),code)

    def test_report_record_digest_and_execution_identity_are_immutable(self):
        b=self.builder();b.publish();b.start()
        row=b.report_row();row['payload']['seed']=11
        self.reject(b,b.envelope('finish',data=dict(report=row)),'execution-start-binding')
        row=b.report_row();row['ref']['digest']='sha256:'+'0'*64
        self.reject(b,b.envelope('finish',data=dict(report=row)),'record-digest')
        b.finish()
        self.reject(b,b.envelope('finish',data=dict(report=b.report_row())),'immutable-execution')

    def test_missing_run_and_incomplete_cleanup_remain_unresolved(self):
        b=self.builder();b.publish();b.start()
        result=b.decision(b.apply('evaluate'))
        self.assertEqual(result['verdict'],'unresolved')
        self.assertEqual(result['counted'],0)
        self.assertEqual([x['verdict'] for x in result['executions']],['unresolved']*4)
        result=b.decision(b.finish(cleanup='incomplete'))
        self.assertEqual(result['verdict'],'unresolved')
        self.assertEqual({x['verdict'] for x in result['branches']},{'unresolved'})
        following=b.plan['payload']['schedule'][1]
        start=dict(execution=following['execution'],scheduled=following['execution'],retry_of=None,reason=None)
        self.assertFalse(b.decision(b.apply('start',data=start))['started'])

    def test_fixed_start_order_and_one_execution_identity(self):
        b=self.builder();b.publish();selected=b.plan['payload']['schedule'][1]
        data=dict(execution=selected['execution'],scheduled=selected['execution'],retry_of=None,reason=None)
        self.reject(b,b.envelope('start',data=data),'fixed-start-order')
        b.start(0)
        data['execution']=b.plan['payload']['schedule'][0]['execution']
        data['scheduled']=data['execution']
        self.reject(b,b.envelope('start',data=data),'execution-already-started')

    def test_retry_keeps_original_failure_and_requires_new_reasoned_identity(self):
        b=self.builder();b.publish();b.start()
        bad=b.report_row();bad['payload']['branches'][0]['outcome']=ref('owner-outcome-definition','wrong')
        bad=c.record('witness-execution-report',bad['ref']['id'],bad['payload'])
        self.assertEqual(b.decision(b.apply('finish',data=dict(report=bad)))['verdict'],'failed')
        scheduled=b.plan['payload']['schedule'][0]['execution']
        retry=ref('witness-execution','retry-one')
        data=dict(execution=retry,scheduled=scheduled,retry_of=scheduled,
                  reason=ref('execution-retry-reason','evidence-corrected'))
        self.assertTrue(b.decision(b.apply('start',data=data))['started'])
        self.assertEqual(b.decision(b.apply('finish',data=dict(report=b.report_row(execution=retry))))['verdict'],'passed')
        for index in range(1,4):
            b.start(index);b.finish(index)
        evaluated=b.decision(b.apply('evaluate'))
        self.assertEqual(len(evaluated['retained_reports']),5)
        self.assertEqual([x['verdict'] for x in evaluated['executions']][:4],
                         ['failed','passed','passed','passed'])
        self.assertEqual(evaluated['executions'][-1]['verdict'],'passed')
        self.assertEqual(evaluated['verdict'],'failed')
        self.assertEqual(evaluated['counted'],2)

    def test_pending_retry_cannot_be_erased_by_a_successful_first_report(self):
        b=self.builder();b.publish();b.start();b.finish()
        scheduled=b.plan['payload']['schedule'][0]['execution']
        retry=ref('witness-execution','retry-pending')
        data=dict(execution=retry,scheduled=scheduled,retry_of=scheduled,
                  reason=ref('execution-retry-reason','reinspect'))
        self.assertTrue(b.decision(b.apply('start',data=data))['started'])
        evaluated=b.decision(b.apply('evaluate'))
        self.assertEqual(evaluated['executions'][-1]['verdict'],'unresolved')
        self.assertEqual(evaluated['verdict'],'unresolved')
        self.assertEqual(evaluated['counted'],0)

    def test_start_and_finish_do_not_require_post_work_evidence(self):
        self.assertNotIn('evidence',w.roles('start'))
        self.assertNotIn('independence',w.roles('start'))
        self.assertNotIn('independence',w.roles('finish'))
        b=self.builder();b.publish()
        empty=b.decision(b.apply('evaluate'))
        self.assertEqual(empty['counted'],0)
        self.assertEqual(empty['independence'],'unresolved')
        selected=b.plan['payload']['schedule'][0]['execution']
        data=dict(execution=selected,scheduled=selected,retry_of=None,reason=None)
        started=b.decision(b.apply('start',data=data,omit=('evidence','independence')))
        self.assertTrue(started['started'])
        finished=b.decision(b.apply('finish',data=dict(report=b.report_row()),
                                      omit=('independence',)))
        self.assertEqual(finished['verdict'],'passed')
        partial=b.decision(b.apply('evaluate'))
        self.assertEqual(partial['counted'],0)
        self.assertEqual(partial['independence'],'unresolved')
        unresolved=b.decision(b.apply('evaluate',omit=('evidence','independence')))
        self.assertEqual(unresolved['counted'],0)
        self.assertEqual(unresolved['verdict'],'unresolved')

    def test_lost_authorization_still_records_conclusive_unknown_finish(self):
        b=self.builder();b.publish();b.start()
        finished=b.decision(b.apply('finish',data=dict(report=b.report_row()),
                                      outcomes={'authorization':'deny'}))
        self.assertEqual(finished['verdict'],'unresolved')
        self.assertEqual(len(b.model._reports),1)
        self.assertEqual(len(finished['branches']),31)
        self.assertEqual({x['verdict'] for x in finished['branches']},{'unresolved'})
        for index in range(1,4):
            b.start(index);b.finish(index)
        result=b.decision(b.apply('evaluate'))
        self.assertEqual(len(result['retained_reports']),4)
        self.assertEqual(result['counted'],0)
        self.assertEqual(result['independence'],'unresolved')
        self.assertEqual(result['verdict'],'unresolved')

    def test_denied_first_publish_can_adopt_distinct_valid_ct46_owner(self):
        b=self.builder();first=copy.deepcopy(b.proof)
        denied=b.decision(b.apply(outcomes={'authorization':'deny'}))
        self.assertFalse(denied['published'])
        self.assertIsNone(b.model._proof_identity)
        self.assertEqual(b.model._proof_history,[])
        self.assertNotIn(c.key(first['receipt']),b.model._bindings)
        alternative,scenario=actual_applicability('applicability-two')
        self.assertNotEqual(first['config']['owner_id'],alternative['config']['owner_id'])
        b.proof=alternative;b.scenario=scenario
        b.plan=b.plan_row('deterministic',('real-thin','real-thin'),('engine-a','engine-b'))
        accepted=b.decision(b.apply())
        self.assertTrue(accepted['published'])
        self.assertEqual(b.model._proof_identity,c.digest(alternative['config']))
        self.assertNotIn(c.key(first['receipt']),b.model._bindings)
        self.reject(b,b.envelope('evaluate',proof=first,
            data=dict(plan=b.model._plan)),'applicability-owner')
        rolled=copy.deepcopy(alternative);rolled['history'].pop()
        self.reject(b,b.envelope('evaluate',proof=rolled,
            data=dict(plan=b.model._plan)),'proof-rollback')

    def test_deterministic_repeat_conflict_is_explicit_and_fails(self):
        b=self.builder();b.publish()
        for index in range(4):
            b.start(index)
            row=b.report_row(index)
            if index==1:
                row['payload']['branches'][1]['outcome']=b.scenario['coverage'][0]['branches'][1]['allowed_unresolved'][0]
                row=c.record('witness-execution-report',row['ref']['id'],row['payload'])
            self.assertEqual(b.decision(b.apply('finish',data=dict(report=row)))['verdict'],'passed')
        result=b.decision(b.apply('evaluate'))
        self.assertEqual(result['verdict'],'failed')
        self.assertEqual(len(result['repeat_conflicts']),1)
        self.assertEqual(result['repeat_conflicts'][0]['verdict'],'failed')

    def test_nondeterministic_distribution_and_frozen_thresholds(self):
        b=self.builder(mode='nondeterministic');assessed,consumed=b.complete()
        result=b.model.resolve(b.model._result,'witness-result')
        self.assertEqual(result['verdict'],'passed')
        self.assertEqual(len(result['distribution']),4*31)
        self.assertEqual({x['seed'] for x in result['distribution']},{7,11})
        self.assertTrue(b.decision(consumed)['result_current'])
        for value,uncertainty,expected in ((11,0,'failed'),(1,3,'failed'),(None,0,'unresolved')):
            with self.subTest(value=value,uncertainty=uncertainty):
                x=self.builder(mode='nondeterministic');x.publish();x.start()
                row=x.report_row(uncertainty=uncertainty)
                row['payload']['branches'][0]['measurement']=value
                row=c.record('witness-execution-report',row['ref']['id'],row['payload'])
                decision=x.decision(x.apply('finish',data=dict(report=row)))
                self.assertEqual(decision['branches'][0]['verdict'],expected)
                self.assertEqual(decision['verdict'],expected)

    def test_original_ct46_tick_cannot_replace_fresh_applicability(self):
        b=self.builder();b.publish();old=copy.deepcopy(b.proof)
        refreshed=b.refresh_proof()
        self.assertEqual(refreshed['history'][-1]['request']['now'],4)
        selected=b.plan['payload']['schedule'][0]['execution']
        data=dict(execution=selected,scheduled=selected,retry_of=None,reason=None)
        self.assertFalse(b.decision(b.apply('start',data=data,proof=old,now=4))['started'])
        self.assertTrue(b.decision(b.apply('start',data=data,proof=refreshed,now=4))['started'])
        self.reject(b,b.envelope('evaluate',proof=old,now=4,
            data=dict(plan=b.model._plan)),'proof-rollback')

    def test_ct46_proof_receipt_and_history_cannot_be_forged(self):
        b=self.builder();bad=copy.deepcopy(b.proof)
        bad['receipt']=ref('witness-design-decision','forged')
        self.reject(b,b.envelope(proof=bad),'proof-receipt')
        bad=copy.deepcopy(b.proof);bad['history'][-1]['request']['now']=999
        self.reject(b,b.envelope(proof=bad))
        self.assertIsNone(b.model.status()['plan'])

    def test_current_predicate_denial_cannot_reuse_favorable_result(self):
        b=self.builder();b.complete()
        denied=b.decision(b.apply('consume',outcomes={'current':'deny'}))
        self.assertFalse(denied['result_current'])
        self.assertEqual(denied['verdict'],'unresolved')
        self.assertEqual(b.model.resolve(b.model._result,'witness-result')['verdict'],'passed')

    def test_consume_requires_exact_current_result_reference(self):
        b=self.builder();b.publish();b.apply('evaluate')
        data=dict(plan=b.model._plan,result=ref('witness-result','other'))
        self.reject(b,b.envelope('consume',data=data),'result-current')

    def test_start_requires_independent_admission_authorization_and_limits(self):
        for role in ('authorization','admission','limits'):
            with self.subTest(role=role):
                b=self.builder();b.publish();selected=b.plan['payload']['schedule'][0]['execution']
                data=dict(execution=selected,scheduled=selected,retry_of=None,reason=None)
                denied=b.decision(b.apply('start',data=data,outcomes={role:'deny'}))
                self.assertFalse(denied['started'])
                self.assertNotIn(selected['id'],b.model._starts)
                self.assertTrue(b.decision(b.apply('start',data=data))['started'])

    def test_missing_expired_and_unknown_protected_inputs_do_not_start(self):
        for options in ({'omit':('admission',)},
                        {'expires':{'authorization':3}},
                        {'outcomes':{'limits':'unknown'}}):
            with self.subTest(options=options):
                b=self.builder();b.publish();result=b.decision(b.apply('start',**options))
                self.assertFalse(result['started'])
                self.assertEqual(b.model._starts,{})

    def test_guard_owner_command_chain_and_source_equivocation_are_exact(self):
        b=self.builder();e=b.envelope();e['guards'][0]['payload']['issuer']='wrong-owner'
        self.reject(b,e,'guard-owner-binding')
        e=b.envelope();e['guards'][0]['payload']['command']='wrong-command'
        self.reject(b,e,'guard-owner-binding')
        e=b.envelope();e['guards'][0]['payload']['previous']=ref('witness-execution-input','wrong')
        self.reject(b,e,'guard-chain')
        b.publish()
        self.reject(b,b.envelope('evaluate',source_revisions={'authorization':1},
            data=dict(plan=b.model._plan)),'source-equivocation')

    def test_proof_cut_request_context_and_guard_validity_fail_atomically(self):
        b=self.builder();e=b.envelope();e['request']['proof_cut']='sha256:'+'0'*64
        self.reject(b,e,'proof-cut')
        e=b.envelope();e['request']['scope']=up.scope('p3')
        self.reject(b,e,'request-context')
        e=b.envelope();e['guards'][0]['payload']['observed_at']=1001
        self.reject(b,e,'guard-validity')

    def test_global_cas_and_idempotency_preserve_one_command(self):
        b=self.builder();e=b.envelope();result=b.model.apply(e)
        before=b.model.snapshot();self.assertEqual(b.model.apply(copy.deepcopy(e)),result)
        self.assertEqual(b.model.snapshot(),before)
        conflict=copy.deepcopy(e);conflict['request']['now']=4
        self.reject(b,conflict,'idempotency-conflict')
        stale=b.envelope('evaluate',data=dict(plan=b.model._plan),expected=None)
        stale['request']['expected']=None
        self.reject(b,stale,'current-clock')
        self.reject(b,b.envelope('evaluate',now=2,
            data=dict(plan=b.model._plan)),'current-clock')

    def test_before_and_after_commit_crash_replay_once(self):
        b=self.builder();e=b.envelope();before=b.model.snapshot()
        with self.assertRaises(w.SimulatedCrash) as pre:b.model.apply(e,fail_at='before_commit')
        self.assertFalse(pre.exception.committed)
        self.assertEqual(b.model.snapshot(),before)
        with self.assertRaises(w.SimulatedCrash) as post:b.model.apply(e,fail_at='after_commit')
        self.assertTrue(post.exception.committed)
        after=b.model.snapshot();self.assertNotEqual(after,before)
        self.assertEqual(b.model.apply(copy.deepcopy(e))['current'],b.model._head)
        self.assertEqual(b.model.snapshot(),after)
        self.assertEqual(len(b.model.history()),1)

    def test_detached_views_and_owned_state_tamper_fail_closed(self):
        b=self.builder();b.publish();before=b.model.snapshot()
        status=b.model.status();history=b.model.history();plan=b.model.resolve(b.model._plan)
        status['plan']=None;history[0]['request']['data']['plan']=None;plan['schedule']=[]
        self.assertEqual(b.model.snapshot(),before)
        b.model._plan=None
        with self.assertRaises(w.Rejection) as caught:b.model.status()
        self.assertEqual(caught.exception.code,'owned-state-integrity')

    def test_strict_numeric_unicode_schema_and_record_bounds(self):
        b=self.builder()
        for value in (True,3.5):
            with self.subTest(value=value):
                self.reject(b,b.envelope(now=value))
        e=b.envelope();e['request']['policy']['digest']+='\n';self.reject(b,e,'schema')
        e=b.envelope();e['request']['policy']['revision']+='\n';self.reject(b,e,'schema')
        e=b.envelope();e['request']['unreviewed']=True;self.reject(b,e,'schema')
        e=b.envelope();e['request']['idempotency']='\ud800';self.reject(b,e)
        with self.assertRaises(w.Rejection) as caught:w.Model(b.config,history=[{} for _ in range(97)])
        self.assertEqual(caught.exception.code,'history-limit')

    def test_catalog_contract_inputs_and_no_claimed_authority(self):
        w.check_source();b=self.builder();wrong=copy.deepcopy(b.config)
        wrong['inputs']['contract_digest']='sha256:'+'0'*64
        with self.assertRaises(w.Rejection) as caught:w.Model(wrong)
        self.assertEqual(caught.exception.code,'contract-inputs')
        result=b.publish()
        for surface in (result,b.model.status()):
            self.assertTrue(all(surface[k] is False for k in w.NO_GRANTS))


CASES={name[5:].replace('_','-'):name for name in vars(WitnessExecutionTests)
       if name.startswith('test_')}


def run_cases():
    expected=w.common.read_json(w.ROOT/'fixtures/cases.json')['cases']
    assert expected==list(CASES)
    tests=WitnessExecutionTests()
    for method in CASES.values():getattr(tests,method)()
    return dict(cases=len(CASES),**w.NO_GRANTS)
