"""CT46 finite Witness design and applicability assertions."""
import copy
import unittest
from unittest.mock import patch

import validate_witness_applicability as v

c=v.c
ACTORS_SHA='921cc2a7d420c069b637e4a3dda39875357e3a09743c84d841ebf1040e80a437'


def ext(kind,name='one',revision='1'):
    return dict(kind=kind,id=name,revision=revision,digest=c.digest([kind,name,revision]))


def lineage_fixture():
    raw=v.launcher.checked(v.ROOT.parent/'lineage_v1/fixtures/actors.json',ACTORS_SHA)
    return v.common.parse_json(raw)['context']


def scope(name):
    b='b2' if name=='p3' else 'b1'
    app='c3' if name=='p3' else 'c1'
    tenant='t3' if name=='p3' else 't1'
    return dict(kind='principal',
        business_application=['ct02.fixture.business_application','fixture.owner',b],
        client_application=['ct02.fixture.client_application','fixture.owner',app],
        tenant=['ct02.fixture.tenant','fixture.owner',tenant],
        principal=['ct02.fixture.principal','fixture.owner',name])


class Builder:
    def __init__(self,authority='scenario'):
        self.config=dict(authority=authority,owner_id='scenario-one' if authority=='scenario' else 'applicability-one',
            actor=dict(scope('p1'),kind='tenant_principal'),scope=scope('p1'),
            lineage=lineage_fixture(),policy=ext('witness-design-policy'),clock=ext('clock'),
            epoch='epoch-one',inputs=v.contract_inputs())
        self.model=v.Model(self.config)
        self.seq=0
        self.scenario=self.scenario_row() if authority=='scenario' else None

    def branch(self,index,mode):
        key=str(index)+'-'+mode
        observation=[dict(interface=ext('observation-interface',key),
            source=ext('owner-observation-source',key),source_kind='authoritative')]
        if index==0 and mode=='positive':
            observation.append(dict(interface=ext('observation-interface','recording'),
                source=ext('owner-observation-source','recording'),source_kind='recording'))
        if index==9 and mode=='positive':
            observation.append(dict(interface=ext('observation-interface','telemetry'),
                source=ext('owner-observation-source','telemetry'),source_kind='telemetry'))
        return dict(ref=ext('witness-branch',key),mode=mode,
            expected=ext('owner-outcome-definition',key),
            absence=None if mode=='positive' else ext('absence-of-unauthorized-effects',key),
            allowed_unresolved=[] if mode=='positive' else [ext('owner-unresolved-outcome',key)],
            observations=observation)

    def scenario_row(self,revision='1',**changes):
        obligations=v.obligations()
        coverage=[]
        for i,item in enumerate(obligations):
            modes=['positive','negative']+(['fault'] if i==4 else [])
            coverage.append(dict(obligation=item['obligation'],owner=item['owner'],
                branches=[self.branch(i,mode) for mode in modes]))
        primary=scope('p1');foreign=scope('p3');peer=scope('p1-sibling')
        tenant={k:v for k,v in primary.items() if k!='principal'};tenant['kind']='tenant'
        cases=[]
        for i,(_,family,sharing) in enumerate(v.SCOPE_CASES):
            cases.append(dict(obligation=obligations[11+i]['obligation'],family=family,
                sharing=sharing,owner_scope=copy.deepcopy(tenant if sharing=='tenant' else primary),
                peer_scope=copy.deepcopy(peer),foreign_scope=copy.deepcopy(foreign),
                integration=ext('synthetic-normalized-integration',str(i))))
        body=dict(inputs=copy.deepcopy(self.config['inputs']),purpose=ext('witness-purpose'),
            subject_class='kernel',fixture=ext('witness-fixture'),sources=[ext('fixture-source')],
            subject_scopes=[primary,foreign],
            high_level={k:ext('witness-'+k.replace('_','-')+'-input') for k in (
                'issuer_intent','grant','authorization','source_cut','capability','eligibility',
                'budget','capacity','data','security','fault','observation')},
            environment=ext('environment-revision'),setup=[ext('setup-step')],
            ordering=ext('ordering-definition'),evaluator=ext('evaluator-definition'),
            sampling=dict(repetitions=2,seeds=[7,11],fault_schedule=ext('fault-schedule')),
            limits=dict(resources=ext('witness-resources-limit'),
                isolation=ext('witness-isolation-limit'),handling=ext('witness-handling-limit'),
                max_steps=100),
            cleanup={k:ext('cleanup-'+k) for k in ('owner','procedure','rollback','completion')},
            stops=[ext('stopping-rule')],valid_from=0,expires_at=1000,
            coverage=coverage,scope_cases=cases)
        body.update(changes)
        return c.record('witness-scenario',self.config['owner_id'],body,revision)

    def assessment(self,scenario=None,environment=None,**changes):
        obligations=v.obligations()
        row=dict(scenario=scenario or ext('witness-scenario','scenario-one'),
            subject=ext('kernel-baseline'),environment=environment or ext('environment-revision'),
            targets=v.target_baseline(),rules=[dict(obligation=x['obligation'],rule=x['rule'])
                for x in obligations])
        row.update(changes)
        return row

    def envelope(self,action=None,data=None,*,proof=None,outcomes=None,omit=(),now=None,
                 source_revisions=None,expires=None,expected='current',idempotency=None):
        self.seq+=1
        if action is None: action='publish' if self.config['authority']=='scenario' else 'evaluate'
        if data is None:
            if action=='publish': data=dict(previous=self.model._scenario,scenario=self.scenario)
            elif action=='revoke': data=dict(scenario=self.model._scenario,reason=ext('revocation-reason'))
            elif action=='consume_scenario': data=dict(scenario=self.model._scenario,
                                                       environment=ext('environment-revision'))
            elif action in ('evaluate','consume'):
                tail=proof['history'][-1]['request']['data'] if proof is not None else {}
                assessment=self.assessment(scenario=tail.get('scenario'),environment=tail.get('environment'))
                data=(dict(previous=self.model._mapping,assessment=assessment) if action=='evaluate'
                      else dict(mapping=self.model._mapping,assessment=assessment))
            else: raise AssertionError(action)
        e=dict(request=None,guards=[],scenario=copy.deepcopy(proof))
        q=dict(issuer=v.OWNERS[self.config['authority']],actor=copy.deepcopy(self.config['actor']),
            scope=copy.deepcopy(self.config['scope']),purpose='witness-design',
            policy=copy.deepcopy(self.config['policy']),clock=copy.deepcopy(self.config['clock']),
            epoch=self.config['epoch'],action=action,idempotency=idempotency or 'ct46-command-'+str(self.seq),
            expected=self.model._head if expected=='current' else expected,
            now=max(self.model._now+1,1) if now is None else now,inputs=[],
            proof_cut=v.proof_cut(proof),data=copy.deepcopy(data))
        e['request']=q
        selected=[]
        for role in v.roles(action):
            if role in omit:continue
            old=self.model._sources.get(role)
            revision=(source_revisions or {}).get(role,int(old['revision'])+1 if old else 1)
            source=ext('witness-'+role+'-input',c.digest(['ct46.source',self.model.config_digest,role]),str(revision))
            selected.append((role,source,(outcomes or {}).get(role,'permit')))
        q['inputs']=v.ordered([dict(role=role,source=source) for role,source,_ in selected])
        for role,source,outcome in selected:
            old=self.model._guard_heads.get(role); authority=v.authority(role)
            payload=dict(role=role,issuer=authority['id'],authority=authority,
                config_digest=self.model.config_digest,
                command_digest=v.command_digest(self.model.config_digest,q),
                purpose='witness-design',source=source,previous=old,
                outcome=outcome,observed_at=0,expires_at=(expires or {}).get(role,1000))
            e['guards'].append(c.record('witness-design-input',
                c.digest(['ct46.input',self.model.config_digest,role]),payload,
                str(int(old['revision'])+1 if old else 1)))
        return e

    def apply(self,action=None,*,fail_at=None,**options):
        return self.model.apply(self.envelope(action,**options),fail_at=fail_at)

    def decision(self,result):return self.model.resolve(result['decision'])

    def proof(self):
        receipt=self.apply('consume_scenario')
        return dict(config=copy.deepcopy(self.config),history=self.model.history(),
                    receipt=receipt['decision'])


class WitnessApplicabilityTests(unittest.TestCase):
    _frozen_proof=None

    @classmethod
    def setUpClass(cls):
        v.check_source()

    def positive_pair(self):
        if type(self)._frozen_proof is None:
            scenario=Builder();self.assertTrue(scenario.decision(scenario.apply())['usable'])
            type(self)._frozen_proof=copy.deepcopy(scenario.proof())
        return Builder('applicability'),copy.deepcopy(type(self)._frozen_proof)

    def reject(self,b,e,code=None):
        before=b.model.snapshot();history=copy.deepcopy(b.model._history);original=copy.deepcopy(e)
        with self.assertRaises(v.Rejection) as caught:b.model.apply(e)
        if code is not None:self.assertEqual(caught.exception.code,code)
        self.assertEqual(b.model.snapshot(),before)
        self.assertEqual(b.model._history,history)
        self.assertEqual(e,original)

    def test_scenario_preserves_exact_fifteen_obligations_and_scope_cases(self):
        b=Builder(); result=b.apply()
        self.assertTrue(b.decision(result)['usable'])
        body=b.model.resolve(b.model._scenario,'witness-scenario')
        self.assertEqual(len(body['coverage']),15)
        self.assertEqual(len(body['scope_cases']),4)
        self.assertEqual([x['obligation'] for x in body['coverage']],
                         [x['obligation'] for x in v.obligations()])
        self.assertEqual([(x['family'],x['sharing']) for x in body['scope_cases']],
                         [(family,sharing) for _,family,sharing in v.SCOPE_CASES])
        self.assertEqual([x['title'] for x in v.obligations()][11:],
                         [x[0] for x in v.SCOPE_CASES])
        self.assertTrue(all({'positive','negative'}<=set(y['mode'] for y in x['branches'])
                            for x in body['coverage']))
        self.assertIn('fault',[x['mode'] for x in body['coverage'][4]['branches']])
        self.assertTrue(any(o['source_kind']=='telemetry' for branch in body['coverage'][9]['branches']
                            for o in branch['observations']))
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_actual_scenario_receipt_yields_fifteen_required_and_zero_extensions(self):
        scenario=Builder();scenario.apply();proof=scenario.proof()
        applicability=Builder('applicability')
        result=applicability.apply(proof=proof,now=scenario.model._now)
        decision=applicability.decision(result)
        self.assertTrue(decision['mapping_complete'])
        self.assertTrue(decision['scenario_current'])
        self.assertEqual([x['classification'] for x in decision['entries']],['required']*15)
        self.assertEqual(decision['extension_members'],[])
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def scenario_reject(self,change,code,revision='1'):
        b=Builder();payload=copy.deepcopy(b.scenario['payload']);change(payload)
        row=c.record('witness-scenario',b.config['owner_id'],payload,revision)
        self.reject(b,b.envelope('publish',data=dict(previous=None,scenario=row)),code)

    def test_coverage_omission_order_and_owner_are_rejected(self):
        self.scenario_reject(lambda p:p['coverage'].pop(),'schema')
        self.scenario_reject(lambda p:p['coverage'].reverse(),'coverage-owner-order')
        self.scenario_reject(lambda p:p['coverage'][0].update(owner=ext('source-owner-declaration','forged')),
                             'coverage-owner-order')

    def test_distinct_scenario_fixture_and_branch_identities(self):
        self.scenario_reject(lambda p:p.update(fixture=ext('witness-fixture','scenario-one')),
                             'scenario-fixture-identity')
        self.scenario_reject(lambda p:p['coverage'][1]['branches'][0].update(
            ref=p['coverage'][0]['branches'][0]['ref']),'branch-identity')

    def test_positive_negative_fault_and_observation_layers_are_explicit(self):
        self.scenario_reject(lambda p:p['coverage'][0]['branches'][1].update(absence=None),
                             'absence-observation-required')
        self.scenario_reject(lambda p:p['coverage'][0]['branches'][0].update(
            observations=[dict(interface=ext('observation-interface','recording'),
                source=ext('owner-observation-source','recording'),source_kind='recording')]),
            'authoritative-observation-required')
        self.scenario_reject(lambda p:p['coverage'][4]['branches'].pop(),'durable-fault-branch')
        self.scenario_reject(lambda p:p['coverage'][9]['branches'][0]['observations'][-1].update(
            source_kind='recording'),'operability-telemetry')

    def test_deterministic_sampling_and_bounded_limit_shape(self):
        self.scenario_reject(lambda p:p['sampling'].update(seeds=[7]),'sampling-count')
        self.scenario_reject(lambda p:p['limits'].update(max_steps=0),'schema')
        self.scenario_reject(lambda p:p['sources'].extend([p['sources'][0]]),'duplicate-sources')

    def test_two_product_and_tenant_peer_scope_cases(self):
        self.scenario_reject(lambda p:p['subject_scopes'].__setitem__(1,scope('p1')),
                             'two-product-lineages')
        self.scenario_reject(lambda p:p['scope_cases'][0].update(peer_scope=scope('p3')),
                             'same-tenant-peer')
        self.scenario_reject(lambda p:p['scope_cases'][1].update(foreign_scope=scope('p1')),
                             'foreign-product-case')
        self.scenario_reject(lambda p:p['scope_cases'][0].update(owner_scope=scope('p1')),
                             'scope-case-owner')

    def test_scope_case_order_and_integration_kind_are_exact(self):
        self.scenario_reject(lambda p:p['scope_cases'].reverse(),'scope-case-order')
        self.scenario_reject(lambda p:p['scope_cases'][0].update(
            integration=ext('unsupported-integration')),'reference-kind-synthetic-normalized-integration')

    def test_protected_design_refusal_and_absence_cannot_publish(self):
        for options in ({'omit':('design',)}, {'outcomes':{'authorization':'deny'}},
                        {'expires':{'source_current':1},'now':1}):
            with self.subTest(options=options):
                b=Builder();result=b.apply(**options)
                self.assertFalse(b.decision(result)['usable'])
                self.assertIsNone(b.model.status()['scenario'])
                self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_expired_scenario_and_revocation_block_consumption(self):
        b=Builder();b.scenario=b.scenario_row(expires_at=1)
        result=b.apply(now=1)
        self.assertFalse(b.decision(result)['usable'])
        admitted=Builder();admitted.apply()
        self.assertTrue(admitted.decision(admitted.apply('consume_scenario'))['usable'])
        revoked=admitted.apply('revoke')
        self.assertTrue(admitted.decision(revoked)['revoked'])
        self.assertFalse(admitted.decision(admitted.apply('consume_scenario'))['usable'])

    def test_scenario_input_highwater_and_version_predecessor(self):
        b=Builder();b.scenario=b.scenario_row(sources=[ext('fixture-source','one','2')])
        b.apply()
        older=b.scenario_row('2',sources=[ext('fixture-source','one','1')])
        result=b.apply('publish',data=dict(previous=b.model._scenario,scenario=older))
        self.assertFalse(b.decision(result)['usable'])
        self.assertEqual(b.model.status()['scenario']['revision'],'1')
        self.reject(b,b.envelope('publish',data=dict(previous=None,scenario=older)),
                    'scenario-predecessor')

    def test_rejected_scenario_candidate_does_not_reserve_revision_or_source(self):
        for options in ({'outcomes':{'authorization':'deny','source_current':'unknown'}},
                        {'omit':('design',)}):
            with self.subTest(options=options):
                scenario=Builder();scenario.apply();previous=scenario.model._scenario
                bad=scenario.scenario_row('2',sources=[ext('fixture-source','one','9')])
                result=scenario.apply('publish',data=dict(previous=previous,scenario=bad),**options)
                denied_result=copy.deepcopy(result);rejected=scenario.decision(result)
                self.assertFalse(rejected['usable'])
                self.assertEqual(scenario.model._scenario,previous)
                self.assertNotIn(c.key(bad['ref']),scenario.model._bindings)
                self.assertEqual(scenario.model._current_inputs[c.slot(ext('fixture-source'))]['revision'],'1')
                # Audit history binds rejected bytes, but does not issue that source fact.
                fixed=scenario.scenario_row('2')
                result=scenario.apply('publish',data=dict(previous=previous,scenario=fixed))
                self.assertTrue(scenario.decision(result)['usable'])
                self.assertEqual(scenario.model._scenario,fixed['ref'])
                proof=scenario.proof();app=Builder('applicability')
                self.assertTrue(app.decision(app.apply(proof=proof,now=scenario.model._now))['mapping_complete'])
                self.assertEqual(scenario.model.resolve(denied_result['decision']),rejected)
                # Once the corrected revision is published it cannot be rebound.
                self.reject(scenario,scenario.envelope('publish',data=dict(previous=fixed['ref'],scenario=bad)),
                            'reference-rebind')

    def test_denied_subject_cannot_poison_later_verified_applicability(self):
        for field,role in (('subject','subject'),('environment','environment')):
            with self.subTest(field=field):
                scenario=Builder();scenario.apply();proof=scenario.proof()
                app=Builder('applicability');tail=proof['history'][-1]['request']['data']
                value=app.assessment(scenario=tail['scenario'],environment=tail['environment'])
                good=copy.deepcopy(value)
                value[field]=ext(value[field]['kind'],value[field]['id'],'999')
                result=app.apply(proof=proof,now=2,outcomes={role:'deny'},
                    data=dict(previous=None,assessment=value))
                historical=app.decision(result);self.assertFalse(historical['mapping_complete'])
                self.assertNotIn(c.slot(value[field]),app.model._current_inputs)
                self.assertNotIn(c.key(value[field]),app.model._bindings)
                proof=scenario.proof()
                current=app.apply(proof=proof,now=3,
                    data=dict(previous=app.model._mapping,assessment=good))
                self.assertTrue(app.decision(current)['mapping_complete'])
                self.assertEqual([x['classification'] for x in app.decision(current)['entries']],['required']*15)
                self.assertEqual(app.model.resolve(result['decision']),historical)

    def test_missing_scenario_proof_or_subject_is_total_unresolved_map(self):
        b=Builder('applicability');result=b.apply()
        decision=b.decision(result)
        self.assertFalse(decision['scenario_current'])
        self.assertEqual(len(decision['entries']),15)
        self.assertEqual({x['classification'] for x in decision['entries']},{'unresolved'})
        other,proof=self.positive_pair();tail=proof['history'][-1]['request']['data']
        assessment=other.assessment(scenario=tail['scenario'],environment=tail['environment'],subject=None)
        result=other.apply(proof=proof,now=2,data=dict(previous=None,assessment=assessment))
        self.assertEqual({x['classification'] for x in other.decision(result)['entries']},{'unresolved'})

    def test_one_missing_rule_is_unresolved_without_erasing_other_rows(self):
        b,proof=self.positive_pair();tail=proof['history'][-1]['request']['data']
        assessment=b.assessment(scenario=tail['scenario'],environment=tail['environment'])
        assessment['rules'].pop()
        result=b.apply(proof=proof,now=2,data=dict(previous=None,assessment=assessment))
        entries=b.decision(result)['entries']
        self.assertEqual([x['classification'] for x in entries].count('required'),14)
        self.assertEqual([x['classification'] for x in entries].count('unresolved'),1)
        self.assertIsNone(entries[-1]['rule'])
        self.assertFalse(b.decision(result)['mapping_complete'])

    def test_forged_rule_is_unresolved_then_exact_rule_recovers(self):
        scenario=Builder();scenario.apply();proof=scenario.proof()
        b=Builder('applicability');tail=proof['history'][-1]['request']['data']
        assessment=b.assessment(scenario=tail['scenario'],environment=tail['environment'])
        accepted=copy.deepcopy(assessment)
        conflict=copy.deepcopy(assessment)
        conflict['rules'][0]['rule']['digest']='sha256:'+'0'*64
        self.reject(b,b.envelope('evaluate',proof=proof,now=2,
            data=dict(previous=None,assessment=conflict)),'reference-rebind')
        assessment['rules'][0]['rule']=ext('witness-applicability-rule',
            assessment['rules'][0]['rule']['id'],'2')
        first=b.apply(proof=proof,now=2,data=dict(previous=None,assessment=assessment))
        self.assertEqual(b.decision(first)['entries'][0]['classification'],'unresolved')
        self.assertTrue(all(x['classification']=='required' for x in b.decision(first)['entries'][1:]))
        proof=scenario.proof()
        recovered=b.apply(proof=proof,now=3,
            data=dict(previous=b.model._mapping,assessment=accepted))
        self.assertTrue(b.decision(recovered)['mapping_complete'])
        self.assertEqual([x['classification'] for x in b.decision(recovered)['entries']],
                         ['required']*15)

    def test_unknown_duplicate_or_out_of_order_rule_rejects_atomically(self):
        for change,code in (
            (lambda a:a['rules'][0].update(obligation=ext('witness-obligation','unknown')),
             'unknown-obligation'),
            (lambda a:a['rules'].__setitem__(1,copy.deepcopy(a['rules'][0])),
             'duplicate-rule-binding'),
            (lambda a:a['rules'].reverse(),'rule-order')):
            with self.subTest(code=code):
                b,proof=self.positive_pair();tail=proof['history'][-1]['request']['data']
                assessment=b.assessment(scenario=tail['scenario'],environment=tail['environment'])
                change(assessment)
                self.reject(b,b.envelope('evaluate',proof=proof,now=2,
                    data=dict(previous=None,assessment=assessment)),code)

    def test_zero_target_is_exact_and_missing_or_tampered_target_is_unknown(self):
        for target in (None,dict(v.target_baseline(),members=[ext('profile','invented')]),
                       dict(v.target_baseline(),section='wrong')):
            with self.subTest(target=target):
                b,proof=self.positive_pair();tail=proof['history'][-1]['request']['data']
                assessment=b.assessment(scenario=tail['scenario'],environment=tail['environment'],
                                        targets=target)
                result=b.apply(proof=proof,now=2,data=dict(previous=None,assessment=assessment))
                decision=b.decision(result)
                self.assertEqual([x['classification'] for x in decision['entries']],['unresolved']*15)
                self.assertIsNone(decision['extension_members'])

    def test_protected_subject_environment_and_target_refusals_do_not_classify_required(self):
        for role in ('subject','environment','targets'):
            with self.subTest(role=role):
                b,proof=self.positive_pair()
                result=b.apply(proof=proof,now=2,outcomes={role:'deny'})
                self.assertEqual([x['classification'] for x in b.decision(result)['entries']],
                                 ['unresolved']*15)

    def test_stale_scenario_tick_then_fresh_consumption_recovers(self):
        scenario=Builder();scenario.apply();proof=scenario.proof()
        b=Builder('applicability')
        first=b.apply(proof=proof,now=2)
        self.assertTrue(b.decision(first)['mapping_complete'])
        stale=b.apply(proof=proof,now=3)
        self.assertFalse(b.decision(stale)['scenario_current'])
        self.assertEqual([x['classification'] for x in b.decision(stale)['entries']],['unresolved']*15)
        fresh=scenario.proof()
        current=b.apply(proof=fresh,now=3)
        self.assertTrue(b.decision(current)['mapping_complete'])

    def test_existing_mapping_consume_requires_fresh_exact_assessment(self):
        scenario=Builder();scenario.apply();proof=scenario.proof()
        b=Builder('applicability');first=b.apply(proof=proof,now=2)
        self.assertTrue(b.decision(first)['mapping_complete'])
        stale=b.apply('consume',proof=proof,now=3)
        self.assertFalse(b.decision(stale)['mapping_complete'])
        fresh=scenario.proof()
        current=b.apply('consume',proof=fresh,now=3)
        self.assertTrue(b.decision(current)['mapping_complete'])
        mismatch=b.assessment(scenario=ext('witness-scenario','other'))
        self.reject(b,b.envelope('consume',proof=fresh,now=4,
                    data=dict(mapping=b.model._mapping,assessment=mismatch)),
                    'mapping-assessment-binding')

    def test_revoked_scenario_and_old_proof_cannot_keep_prior_mapping_current(self):
        scenario=Builder();scenario.apply();old=scenario.proof()
        b=Builder('applicability');b.apply(proof=old,now=2)
        scenario.apply('revoke');revoked=scenario.proof()
        result=b.apply(proof=revoked,now=scenario.model._now)
        self.assertFalse(b.decision(result)['scenario_current'])
        self.assertEqual([x['classification'] for x in b.decision(result)['entries']],['unresolved']*15)
        self.reject(b,b.envelope('evaluate',proof=old,now=5),
                    'scenario-history-rollback')

    def test_scenario_receipt_and_history_prefix_are_not_optional(self):
        b,proof=self.positive_pair();bad=copy.deepcopy(proof)
        bad['receipt']=ext('witness-design-decision','invented')
        self.reject(b,b.envelope('evaluate',proof=bad,now=2),'scenario-receipt')
        scenario=Builder();scenario.apply();first=scenario.proof()
        app=Builder('applicability');app.apply(proof=first,now=2)
        second=scenario.proof();app.apply(proof=second,now=3)
        self.reject(app,app.envelope('evaluate',proof=first,now=4),'scenario-history-rollback')

    def test_journals_reject_other_owner_actions(self):
        scenario=Builder();app=Builder('applicability')
        e=scenario.envelope('evaluate',data=dict(previous=None,
            assessment=scenario.assessment()))
        self.reject(scenario,e,'sole-writer')
        e=app.envelope('publish',data=dict(previous=None,scenario=scenario.scenario))
        self.reject(app,e,'sole-writer')

    def test_guard_owner_command_and_input_cut_are_exact(self):
        b=Builder();e=b.envelope()
        row=copy.deepcopy(e['guards'][0]);row['payload']['issuer']='BP05-WitnessScenario'
        e['guards'][0]=c.record('witness-design-input',row['ref']['id'],row['payload'])
        self.reject(b,e,'guard-owner')
        e=b.envelope();e['request']['inputs']=[]
        self.reject(b,e,'request-input-cut')
        e=b.envelope();row=copy.deepcopy(e['guards'][0]);row['payload']['command_digest']=c.digest('wrong')
        e['guards'][0]=c.record('witness-design-input',row['ref']['id'],row['payload'])
        self.reject(b,e,'guard-binding')

    def test_source_subject_rebinding_and_equivocation_fail_closed(self):
        b=Builder();b.apply()
        newer=b.scenario_row('2',expires_at=900)
        self.reject(b,b.envelope('publish',data=dict(previous=b.model._scenario,scenario=newer),
                    source_revisions={'design':1}),'source-subject-rebind')
        app,proof=self.positive_pair();app.apply(proof=proof,now=2)
        app.apply('consume',proof=proof,now=3)
        self.reject(app,app.envelope('consume',proof=proof,now=4,
                    source_revisions={'source_current':2},
                    outcomes={'source_current':'deny'}),'source-equivocation')

    def test_stale_source_highwater_never_restores_old_permit(self):
        app,proof=self.positive_pair();app.apply(proof=proof,now=2)
        app.apply('consume',proof=proof,now=3)
        app.apply('consume',proof=proof,now=4)
        result=app.apply('consume',proof=proof,now=5,source_revisions={'source_current':2})
        self.assertEqual(app.decision(result)['verdicts']['source_current'],'unknown')
        self.assertEqual([x['classification'] for x in app.decision(result)['entries']],
                         ['unresolved']*15)

    def test_global_cas_idempotency_and_exact_replay(self):
        b=Builder();e=b.envelope();first=b.model.apply(e)
        before=b.model.snapshot()
        self.assertEqual(b.model.apply(copy.deepcopy(e)),first)
        self.assertEqual(b.model.snapshot(),before)
        self.reject(b,b.envelope(expected=None),'expected-current')
        self.reject(b,b.envelope(idempotency=e['request']['idempotency']),
                    'idempotency-payload-conflict')

    def test_before_and_after_commit_crashes_preserve_one_history(self):
        b=Builder();e=b.envelope();before=b.model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as pre:b.model.apply(e,fail_at='before_commit')
        self.assertFalse(pre.exception.committed)
        self.assertEqual(b.model.snapshot(),before)
        with self.assertRaises(v.SimulatedCrash) as post:b.model.apply(e,fail_at='after_commit')
        self.assertTrue(post.exception.committed)
        after=b.model.snapshot();self.assertNotEqual(after,before)
        self.assertEqual(b.model.apply(copy.deepcopy(e))['current'],b.model._head)
        self.assertEqual(b.model.snapshot(),after)

    def test_detached_reads_and_internal_tamper_detection(self):
        b=Builder();b.apply();before=b.model.snapshot()
        status=b.model.status();history=b.model.history();decision=b.model.resolve(b.model._scenario)
        status['scenario']=None
        history[0]['request']['data']['scenario']=None
        decision['expires_at']=0
        self.assertEqual(b.model.snapshot(),before)
        b.model._sources['design']=ext('witness-design-input','tampered')
        with self.assertRaises(v.Rejection) as caught:b.model.status()
        self.assertEqual(caught.exception.code,'owned-state-integrity')

    def test_strict_numeric_encoding_closed_schema_and_bounded_proof(self):
        b=Builder()
        for now,code in ((1.0,'integer-only'),(True,'schema')):
            with self.subTest(now=now):self.reject(b,b.envelope(now=now),code)
        e=b.envelope();e['request']['policy']['digest']+='\n'
        self.reject(b,e,'schema')
        e=b.envelope();e['request']['policy']['revision']+='\n'
        self.reject(b,e,'schema')
        e=b.envelope();e['request']['unreviewed']=True
        self.reject(b,e,'schema')
        app=Builder('applicability')
        proof=dict(config=copy.deepcopy(b.config),history=[{} for _ in range(17)],
                   receipt=ext('witness-design-decision'))
        self.reject(app,app.envelope('evaluate',proof=proof,
            data=dict(previous=None,assessment=app.assessment())),'scenario-proof-limit')
        with self.assertRaises(v.Rejection) as caught:v.Model(b.config,history=[{} for _ in range(17)])
        self.assertEqual(caught.exception.code,'history-limit')

    def test_catalog_projection_and_contract_inputs_are_locked(self):
        v.check_source();b=Builder();bad=copy.deepcopy(b.config)
        bad['inputs']['contract_digest']='sha256:'+'0'*64
        with self.assertRaises(v.Rejection) as caught:v.Model(bad)
        self.assertEqual(caught.exception.code,'architecture-contract-inputs')
        original=v.common.read_json
        def altered(path):
            value=original(path)
            if str(path).endswith('/witness_applicability_v1/catalog.json'):
                value=copy.deepcopy(value);value['sources']=[]
            return value
        with patch.object(v.common,'read_json',side_effect=altered):
            with self.assertRaises(v.Rejection) as caught:v.check_source()
        self.assertEqual(caught.exception.code,'catalog-revision')


CASES={
    'fifteen-obligations-four-scopes':'test_scenario_preserves_exact_fifteen_obligations_and_scope_cases',
    'actual-receipt-required-zero-extensions':'test_actual_scenario_receipt_yields_fifteen_required_and_zero_extensions',
    'coverage-order-owner-omission':'test_coverage_omission_order_and_owner_are_rejected',
    'scenario-fixture-branch-identity':'test_distinct_scenario_fixture_and_branch_identities',
    'branch-and-observation-layers':'test_positive_negative_fault_and_observation_layers_are_explicit',
    'deterministic-sampling-limits':'test_deterministic_sampling_and_bounded_limit_shape',
    'two-product-tenant-peer-scopes':'test_two_product_and_tenant_peer_scope_cases',
    'scope-case-order-integration':'test_scope_case_order_and_integration_kind_are_exact',
    'protected-design-refusal':'test_protected_design_refusal_and_absence_cannot_publish',
    'scenario-expiry-revocation':'test_expired_scenario_and_revocation_block_consumption',
    'scenario-current-predecessor':'test_scenario_input_highwater_and_version_predecessor',
    'rejected-scenario-candidate-recovery':'test_rejected_scenario_candidate_does_not_reserve_revision_or_source',
    'denied-subject-recovery':'test_denied_subject_cannot_poison_later_verified_applicability',
    'missing-proof-or-subject':'test_missing_scenario_proof_or_subject_is_total_unresolved_map',
    'one-missing-rule':'test_one_missing_rule_is_unresolved_without_erasing_other_rows',
    'forged-rule-recovery':'test_forged_rule_is_unresolved_then_exact_rule_recovers',
    'rule-unknown-duplicate-order':'test_unknown_duplicate_or_out_of_order_rule_rejects_atomically',
    'zero-target-currentness':'test_zero_target_is_exact_and_missing_or_tampered_target_is_unknown',
    'protected-subject-environment-target':'test_protected_subject_environment_and_target_refusals_do_not_classify_required',
    'stale-tick-fresh-receipt':'test_stale_scenario_tick_then_fresh_consumption_recovers',
    'mapping-consume-exact-assessment':'test_existing_mapping_consume_requires_fresh_exact_assessment',
    'revoked-scenario-old-map':'test_revoked_scenario_and_old_proof_cannot_keep_prior_mapping_current',
    'scenario-receipt-prefix':'test_scenario_receipt_and_history_prefix_are_not_optional',
    'separate-journal-writers':'test_journals_reject_other_owner_actions',
    'guard-owner-command-input-cut':'test_guard_owner_command_and_input_cut_are_exact',
    'source-rebind-equivocation':'test_source_subject_rebinding_and_equivocation_fail_closed',
    'source-highwater':'test_stale_source_highwater_never_restores_old_permit',
    'global-cas-replay':'test_global_cas_idempotency_and_exact_replay',
    'transaction-crash':'test_before_and_after_commit_crashes_preserve_one_history',
    'detached-owner-state':'test_detached_reads_and_internal_tamper_detection',
    'strict-bounded-schema':'test_strict_numeric_encoding_closed_schema_and_bounded_proof',
    'catalog-input-lock':'test_catalog_projection_and_contract_inputs_are_locked',
}


def run_cases():
    expected=v.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    assert expected==list(CASES)
    tests=WitnessApplicabilityTests()
    for method in CASES.values():getattr(tests,method)()
    return dict(cases=len(CASES),**v.NO_GRANTS)
