"""CT72 finite paired owner joins; function-only vectors are not live proof."""
import copy
import runpy
import sys
import types
import unittest
from unittest.mock import patch

import validate_production_activation as v
from fixtures import (Harness, shared_chain, assert_independent_harness_templates,
                      environment_fixture, ref, fast_schema_preflight, set_fixture,kernel_fixture)


class PredicateTests(unittest.TestCase):
    def test_native_policy_forks_and_shorter_current_cuts_cannot_join(self):
        first=kernel_fixture.policy_fixture.Builder(name='ct72-native-policy',gate='ModuleAdmissionGate')
        second=kernel_fixture.policy_fixture.Builder(name='ct72-native-policy',gate='ModuleAdmissionGate')
        first.create();second.create()
        first.inspect(extra=[ref('gate-subject','leaf')],now=2)
        second.inspect(extra=[ref('gate-subject','root')],now=2)
        self.assertEqual(first.config,second.config);self.assertEqual(first.row,second.row)
        self.assertNotEqual(first.model.history(),second.model.history())
        label='policy:'+v.u.digest({k:first.config[k] for k in ('gate','scope','purpose')})
        def cut(model):return dict(config=v.u.digest(model.config),journal=[v.u.digest(x) for x in model.history()])
        def reading(value):return dict(formal=dict(bp05=dict(cuts={label:value})))
        original=cut(first.model);other=cut(second.model)
        # This is only a cut-comparison vector, never a positive member proof.
        v.shared_policy_knowledge(first.config,[reading(original),reading(copy.deepcopy(original))])
        shorter=copy.deepcopy(original);shorter['journal'].pop()
        changed=copy.deepcopy(original);changed['config']=v.u.digest('another owner')
        for bad in (other,shorter,changed):
            with self.subTest(cut=bad),self.assertRaises(v.Rejection) as error:
                v.shared_policy_knowledge(first.config,[reading(original),reading(bad)])
            self.assertEqual(error.exception.code,'shared-policy-owner-cut')
        with self.assertRaises(v.Rejection) as missing:
            v.shared_policy_knowledge(first.config,[reading(original),dict(formal=dict(bp05=dict(cuts={})))])
        self.assertEqual(missing.exception.code,'shared-policy-proof-required')

    def test_native_pair_schema_and_original_module_namespace(self):
        fast_schema_preflight()
        self.assertIs(set_fixture.v,v.u)
        self.assertIs(v.u.launcher,v.integration.original_run)
        self.assertIs(v.u.pins,v.integration.original_pins)
        self.assertIsNot(v.launcher,v.u.launcher)
        self.assertIsNot(v.pins,v.u.pins)
        self.assertEqual(v.integration.UPSTREAM.name,'shared_evidence_group_v1')
        self.assertIs(v.u.group.trust,v.v)
        self.assertIs(v.u.group.g,v.g)
        sentinel=types.ModuleType('validate_evaluation')
        with patch.dict(sys.modules,{'validate_evaluation':sentinel}):
            loaded=runpy.run_path(str(v.ROOT/'tests/fixtures.py'))
            self.assertIs(sys.modules['validate_evaluation'],sentinel)
            self.assertIs(loaded['evaluation_fixture'].v,v.ev)

    def data(self):
        return dict(expires_at=100, deployment=dict(content=dict(formal_activation=dict(members=['member']))),
            gate=dict(observed_at=2,status='passed',result=dict(payload=dict(valid_from=0,expires_at=100))),
            freeze=dict(observed_at=2,status='frozen',decision=dict(payload=dict(expires_at=100))),
            evaluation=dict(observed_at=2,status='satisfied'),
            formal=dict(payload=dict(state='required',valid_from=0,expires_at=100)),
            policy=dict(payload=dict(valid_from=0,expires_at=100,conditions=dict(a=dict(status='satisfied')),limits={})), limits={})

    def test_unknown_current_proof_dominates_refusal(self):
        data=self.data(); data['policy']['payload']['conditions']['a']['status']='violated'
        self.assertEqual(v.outcome(data,2,True,'unknown'),'unresolved')
        data['gate']=None
        self.assertEqual(v.outcome(data,2,True,'refuse'),'unresolved')

    def test_conclusive_refusal_cannot_approve(self):
        with patch.object(v,'within',return_value=True):
            self.assertEqual(v.outcome(self.data(),2,True,'refuse'),'denied')
            self.assertEqual(v.outcome(self.data(),2,True,'permit'),'approved')

    def test_expiry_empty_members_and_unknown_declaration(self):
        for change in ('expiry','empty','unknown'):
            data=self.data()
            if change=='expiry': data['expires_at']=2
            elif change=='empty': data['deployment']['content']['formal_activation']['members']=[]
            else: data['formal']['payload']['state']='unknown'
            self.assertEqual(v.outcome(data,2,True,'permit'),'unresolved')

    def test_private_projection_commits_original_member_and_issuer(self):
        ref=dict(kind='formal-activation-set',id='set',revision='1',digest=v.digest('set'))
        member=dict(activation=dict(ref=dict(kind='provider-activation-decision',id='native',revision='1',digest=v.digest('native'))),admission=dict(kind='formal-admission',id='admit',revision='1',digest=v.digest('admit')))
        row=v.member_projection(ref,member)
        self.assertEqual(row['ref']['owner'],v.PROJECTION_OWNER)
        self.assertEqual(row['payload']['original_activation'],member['activation']['ref'])
        self.assertEqual(row['payload']['original_admission'],member['admission'])
        changed=copy.deepcopy(member);changed['activation']['ref']['digest']=v.digest('changed')
        self.assertNotEqual(v.member_projection(ref,changed)['ref'],row['ref'])
        projection=v.admission_projection(ref,member,dict(kind='module',id='module'))
        self.assertEqual(projection['kind'],'formal-module-admission')
        self.assertEqual(member['activation']['ref']['kind'],'provider-activation-decision')

    def test_fake_owner_and_reserved_stop_budget(self):
        with self.assertRaises(v.u.ERRORS): v.activation_projection(object())
        self.assertFalse(v.history_room([{}]*23,{},'observe'))
        self.assertTrue(v.history_room([{}]*23,{},'invalidate'))
        self.assertFalse(v.history_room([{}]*24,{},'invalidate'))
        self.assertFalse(v.history_room([], 'x'*(33*1024*1024), 'observe'))
        codec=v.history_codec
        overhead=codec.measure(codec.pack([[]],codec.BUDGET_CONTEXT))[1]['nodes']
        for limit,action in ((180000,'observe'),(200000,'invalidate')):
            event=[None]*(limit-overhead)
            wire=codec.pack([event],codec.BUDGET_CONTEXT,closing=action=='invalidate')
            self.assertEqual(codec.measure(wire)[1]['nodes'],limit)
            self.assertTrue(v.history_room([],event,action))
            self.assertFalse(v.history_room([],event+[None],action))
        self.assertTrue(v.history_room([],[None]*(180001-overhead),'invalidate'))
        # Ordinary full expansion independently reserves 20000 nodes for closure.
        event=dict(kind='ct72-activation-observation',proof=dict(history=[[None]*97990]))
        history=[event]*9;pending=copy.deepcopy(event);pending['proof']['padding']=[]
        used=codec.measure([*history,pending],nodes=codec.EXPANDED_NODES)[1]['nodes']
        pending['proof']['padding']=[None]*(980000-used)
        self.assertEqual(codec.measure([*history,pending],nodes=codec.EXPANDED_NODES)[1]['nodes'],980000)
        self.assertTrue(v.history_room(history,pending,'observe'))
        pending['proof']['padding'].append(None)
        self.assertFalse(v.history_room(history,pending,'observe'))
        self.assertTrue(v.history_room(history,pending,'invalidate'))

    def carriage_config(self,name):
        env=environment_fixture.Builder(name=name,usage='deployment')
        return dict(owner=v.OWNER,owner_id=name,
            **{field:copy.deepcopy(env.config[field]) for field in ('actor','scope','lineage','purpose')},inputs=v.inputs())

    def test_owned_carriage_restore_context_integrity_and_aliases(self):
        config=self.carriage_config('ct72-carriage-restore');model=v.Model(config)
        model._capacity_stop(2,'current-proof');wire=model.carriage();history=model.history()
        rebuilt=v.Model(config,carriage=wire)
        self.assertTrue(v.u.m.same(rebuilt.snapshot(),model.snapshot()))
        self.assertEqual(rebuilt.history(),history)
        with self.assertRaises(v.Rejection):v.Model(config,history,carriage=wire)
        with self.assertRaises(v.Rejection):v.Model(dict(config,owner_id='other-owner'),carriage=wire)
        old=copy.deepcopy(config);old['inputs']['encoding']='veronica-ct72-production-activation-jcs-v1'
        with self.assertRaises(v.Rejection):v.Model(old,carriage=wire)
        changed=copy.deepcopy(wire);changed['events'][0]['event']['now']=3
        altered=v.Model(config,carriage=changed)
        self.assertNotEqual(altered.history(),model.history())
        # A new valid closed history is no grant. Owned state cannot silently diverge.
        self.assertTrue(altered._closed);self.assertIsNone(altered._decision)
        detached=model.carriage();detached['events'].clear()
        self.assertEqual(model.history(),history)
        for target in ('_history','_carriage'):
            damaged=v.Model(config,carriage=wire)
            if target=='_history':damaged._history[0]['now']=3
            else:damaged._carriage['events'][0]['event']['now']=3
            with self.subTest(target=target),self.assertRaises(v.Rejection) as error:damaged.snapshot()
            self.assertEqual(error.exception.code,'owned-state-integrity')
        for field in ('encoding','context'):
            damaged=copy.deepcopy(wire);damaged[field]='unrecognized'
            with self.subTest(field=field),self.assertRaises(v.Rejection):v.Model(config,carriage=damaged)

    def test_failed_carriage_stage_preserves_both_owned_histories(self):
        config=self.carriage_config('ct72-carriage-stage');model=v.Model(config)
        before=copy.deepcopy(model._view())
        original=v.history_codec.pack;context=v.history_codec.context(config)
        def failed(events,owner_context,**kwargs):
            if owner_context==context:raise v.history_codec.Capacity('injected owned stage')
            return original(events,owner_context,**kwargs)
        with patch.object(v.history_codec,'pack',failed):
            with self.assertRaises(v.Rejection) as error:model._capacity_stop(2)
        self.assertEqual(error.exception.code,'history-limit')
        self.assertTrue(v.u.m.same(model.snapshot(),before))
        self.assertEqual(model.history(),[])
        model._capacity_stop(2)
        self.assertTrue(v.Model(config,carriage=model.carriage())._closed)

    def test_capacity_closure_before_first_approval_is_durable(self):
        env=environment_fixture.Builder(name='ct72-capacity-empty',usage='deployment')
        config=dict(owner=v.OWNER,owner_id='ct72-capacity-empty',
            **{name:copy.deepcopy(env.config[name]) for name in ('actor','scope','lineage','purpose')},inputs=v.inputs())
        for reason in ('capacity','current-proof'):
            model=v.Model(config);model._capacity_stop(2,reason)
            history=model.history()
            self.assertEqual(history,[dict(kind='ct72-capacity-closed',now=2,reason=reason)])
            restored=v.Model(config,history)
            self.assertTrue(restored._closed)
            self.assertTrue(v.u.m.same(restored.snapshot(),model.snapshot()))
            with self.assertRaises(v.Rejection) as error:restored.observe({})
            self.assertEqual(error.exception.code,'owner-closed')
            for changed in ([*history,*history],[dict(history[0],extra=True)]):
                with self.assertRaises(v.Rejection):v.Model(config,changed)

    def test_complete_qualification_mapping_retains_ref_and_payload(self):
        member=dict(activation=dict(ref=v.u.c.record('provider-activation-decision','native',{})['ref']),
                    admission=v.u.c.record('formal-admission','admit',{})['ref'])
        second=copy.deepcopy(member);second['activation']['ref']['id']='native-second';second['admission']['id']='admit-second'
        body=dict(issuer=v.u.f.OWNER,purpose='formal',members=[member,second])
        native=v.u.c.record('formal-activation-set','set',body)['ref']
        modules=[ref('module-subject','actual-module-'+str(i)) for i in (1,2)]
        payload=dict(state='known',activation_set=v.set_projection(native,body)['ref'],
            members=v.ordered([dict(activation=v.member_projection(native,m)['ref'],
                          admission=v.admission_projection(native,m,module),module=module) for m,module in zip(body['members'],modules)]))
        mapping=v.g.mapping_projection('gate-module-map','BP02 Formal Admission Authority','mapping',payload)
        v.qualification_member_mapping(mapping,native,body,modules)
        for case in ('digest','member','owner','extra','payload-only','omit','swapped'):
            changed=copy.deepcopy(mapping)
            if case=='digest':changed['ref']['digest']=v.digest('tampered')
            elif case=='member':
                substituted=copy.deepcopy(payload);substituted['members'][0]['module']=ref('module-subject','another-module')
                changed=v.g.mapping_projection('gate-module-map','BP02 Formal Admission Authority','mapping',substituted)
            elif case=='owner':changed['ref']['owner']='wrong-owner'
            elif case=='extra':changed['extra']=True
            elif case in ('omit','swapped'):
                substituted=copy.deepcopy(payload)
                if case=='omit':substituted['members'].pop()
                else:substituted['members'][0]['module'],substituted['members'][1]['module']=substituted['members'][1]['module'],substituted['members'][0]['module']
                changed=v.g.mapping_projection('gate-module-map','BP02 Formal Admission Authority','mapping',substituted)
            else:changed.pop('ref')
            with self.subTest(case=case),self.assertRaises(v.Rejection):
                v.qualification_member_mapping(changed,native,body,modules)

    def test_current_typed_environment_requires_exact_activation_fact(self):
        expected=ref('formal-activation-set','required-set',v.PROJECTION_OWNER)
        for case in ('exact','different','extra','unknown'):
            with self.subTest(case=case):
                env=environment_fixture.Builder(name='ct72-fact-'+case,usage='deployment')
                facts=copy.deepcopy(env.document['content']['facts'])
                facts['activation']['references']=[copy.deepcopy(expected)]
                if case=='different':facts['activation']['references'][0]['digest']=v.digest('different-set')
                if case=='extra':facts['activation']['references']=v.ordered([*facts['activation']['references'],ref('formal-activation-set','extra-set',v.PROJECTION_OWNER)])
                if case=='unknown':facts['activation']=dict(state='unknown',reason=ref('environment-gap-reason'))
                env.document=env.environment(facts=facts)
                env.create();checked=env.inspect(now=2)
                reference=v.e.environment_ref(env.document)
                deployment=dict(content=dict(environment=reference,formal_activation=dict(ref=expected)))
                if case=='exact':
                    v.deployment_environment_binding(env.model,checked['assessment'],deployment,2,env.config)
                else:
                    with self.assertRaises(v.Rejection) as error:
                        v.deployment_environment_binding(env.model,checked['assessment'],deployment,2,env.config)
                    self.assertEqual(error.exception.code,'deployment-environment-activation')


class ActualConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.chain=shared_chain()

    def setUp(self): self.h=Harness(self.chain)

    def grants_false(self,result):
        for name in v.NO_GRANTS:self.assertFalse(result[name],name)

    def advance_unknown(self,bundle,index):
        row=bundle['members'][index]
        i=next(i for i,x in enumerate(row['inspections']) if x['payload']['owner_role']=='module')
        before=row['inspections'][i]['payload'];source=before['source']
        newer=v.u.c.record(source['kind'],source['id'],
            dict(reason='ct72 independently observed unavailable source'),
            str(int(source['revision'])+1))['ref']
        row['inspections'][i]=v.u.inspection(row['module'],before['role'],newer,'unknown',
            self.chain.set_harness.config,bundle['envelope'],self.chain.now,
            expires_at=before['expires_at'])
        return newer

    def test_00_actual_two_member_dependency_qualification_evaluation_readiness_and_approval(self):
        h=self.h; c=self.chain
        body=c.set_model.resolve(c.set_ref);projection=v.set_projection(c.set_ref,body)
        self.assertEqual(c.deployment_doc['content']['formal_activation']['ref'],projection['ref'])
        self.assertNotIn('owner',c.set_ref)
        self.assertEqual(projection['payload']['original_ref'],c.set_ref)
        self.assertEqual(projection['payload']['original_issuer'],v.u.f.OWNER)
        self.assertEqual(projection['payload']['original_set'],body)
        original_results={v.key(formal.module_ref):formal.module_gate_result for _,formal in c.module_rows}
        for _,formal in c.module_rows:
            self.assertIs(formal.module_adapter.group,c.pair.group)
            self.assertIs(formal.module_evidence.policy.model,c.pair.group.policy)
            self.assertIs(formal.module_sources,c.pair.group.sources)
        slots=[]
        for gate,entry in c.gates.items():
            cfg=entry['adapter'].model.config;head=entry['adapter'].model._head
            self.assertEqual(cfg['owner_id'],'ct72-gate:'+v.g.digest([gate,cfg['subject'],cfg['actor'],cfg['scope'],cfg['purpose'],cfg['inputs']])[7:])
            slots.append((head['kind'],head['owner'],head['id']))
        self.assertEqual(len(slots),3)
        self.assertEqual(len(set(slots)),3)
        self.assertEqual([row['result'] for row in c._rows['DeploymentQualificationGate']['assessment']['predecessors']], [original_results[v.key(row['module'])] for row in c.module_mapping['members']])
        self.assertEqual(len(body['members']),2)
        self.assertEqual(sum(len(member['dependencies']) for member in body['members']),1)
        self.assertEqual(c.pair.root.formal.module_document['content']['dependencies'],[c.pair.leaf.formal.module_ref])
        self.assertNotIn('dependencies',c.deployment_doc['content'])
        self.assertEqual(len(c.module_mapping['members']),2)
        self.assertEqual(len(c.readiness_live['test_environments']),2)
        self.assertEqual(c.environment_ref,c.evaluation_subject['content']['environment'])
        self.assertEqual(c.evaluation_subject['content']['formal_activation'],c.formal_activation)
        self.assertNotEqual(c.environment_ref,c.set_model.resolve(c.set_ref)['environment'])
        with patch.object(v,'deployment_environment_binding',wraps=v.deployment_environment_binding) as binding:
            issued=h.apply(); self.assertEqual(issued['status'],'approved');self.grants_false(issued)
            pending=[h.model._history];nodes=0
            while pending:
                item=pending.pop();nodes+=1
                if type(item) is dict:pending.extend(item.keys());pending.extend(item.values())
                elif type(item) is list:pending.extend(item)
            print('ct72 first approval history nodes=%d bytes=%d'%(nodes,len(v.u.l.a.raw(h.model._history))),flush=True)
            inspected=h.apply('inspect');self.assertEqual(inspected['status'],'approved')
            used=h.consume(inspected['receipt']);self.assertEqual(used['status'],'approved');self.grants_false(used)
            self.assertGreaterEqual(binding.call_count,3)
        self.assertNotEqual(used['receipt'],inspected['receipt'])
        with self.assertRaises(v.Rejection):h.consume(inspected['receipt'])
        row=h.model.resolve(issued['decision'])
        self.assertIsNotNone(row['payload']['activation_observation'])
        rebuilt=v.Model(h.config,h.model.history())
        self.assertTrue(v.u.m.same(rebuilt.snapshot(),h.model.snapshot()))
        wire=h.model.carriage();restored=v.Model(h.config,carriage=wire)
        self.assertTrue(v.u.m.same(restored.snapshot(),h.model.snapshot()))
        logical=v.history_codec.measure(h.model.history(),nodes=v.history_codec.EXPANDED_NODES)[1]
        physical=v.history_codec.measure(wire)[1]
        self.assertGreater(logical['nodes'],180000)
        self.assertLessEqual(physical['nodes'],180000)
        print('ct72 fresh-consume full history expanded=%s stored=%s'%(logical,physical),flush=True)

    def test_absent_current_set_proof_is_unresolved(self):
        h=self.h; q=h.envelope()
        result=h.model.apply(q,activation=None,**h.live)
        self.assertEqual(result['status'],'unresolved');self.grants_false(result)

    def test_native_qualification_requires_both_exact_module_gate_predecessors(self):
        original=self.chain._rows['DeploymentQualificationGate']['assessment']
        for case in ('omit-first','omit-second','swap','substitute-result'):
            data=copy.deepcopy(original)
            if case.startswith('omit'):data['predecessors'].pop(0 if case=='omit-first' else 1)
            elif case=='swap':data['predecessors'].reverse()
            else:data['predecessors'][1]['result']=copy.deepcopy(data['predecessors'][0]['result'])
            with self.subTest(case=case),self.assertRaises(v.g.Rejection):
                v.g.assess(data,self.chain.now,True,self.h.model.schemas.gate)

    def test_binding_and_member_projection_substitution_are_refused(self):
        h=self.h;q=h.envelope();bundle=h.bundle(q)
        bundle['binding']=copy.deepcopy(bundle['binding']);bundle['binding']['payload']['deployment_environment']['digest']=v.digest('wrong-environment')
        result=h.model.apply(q,activation=bundle,**h.live)
        self.assertEqual(result['status'],'unresolved')
        q=h.envelope();q['data']['deployment']['content']['formal_activation']['members']=[]
        with self.assertRaises((*v.u.ERRORS,v.Rejection)):h.model.apply(q,activation=h.bundle(),**h.live)

    def test_missing_inspection_dominates_negative_policy(self):
        h=self.h; conditions=copy.deepcopy(h.data['policy']['payload']['conditions'])
        conditions['operations']['status']='violated';h.policy(conditions=conditions)
        q=h.envelope();bundle=h.bundle(q);bundle['members'][0]['inspections'].pop()
        result=h.model.apply(q,activation=bundle,**h.live)
        self.assertEqual(result['status'],'unresolved')

    def test_denied_authorization_preserves_observation_without_approval(self):
        h=self.h;result=h.apply(authorization='deny')
        self.assertFalse(result['applied']);self.assertIsNone(result['decision'])
        self.assertIsNotNone(h.model._activation_latest)
        self.assertEqual(len(h.model.history()),2)
        self.assertTrue(v.u.m.same(v.Model(h.config,h.model.history()).snapshot(),h.model.snapshot()))

    def test_stale_cas_does_not_remove_observed_adverse_knowledge(self):
        h=self.h;h.apply();q=h.envelope('inspect',expected=None);bundle=h.bundle(q)
        bundle['members'][0]['inspections'].pop()
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=bundle,**h.live)
        self.assertTrue(h.model._invalidated)
        proof=h.model.resolve(h.model._activation_latest)['payload']
        self.assertEqual(proof['status'],'unknown')
        self.assertTrue(h.model._activation_states)

    def test_same_tick_current_proof_loss_latches_stop_and_cannot_revive(self):
        h=self.h;issued=h.apply();checked=h.apply('inspect')
        bundle=h.bundle();bundle['members'][0]['inspections'].pop()
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'],activation=bundle)
        self.assertTrue(h.model._invalidated)
        stopped=h.model.resolve(h.model._head);self.assertEqual(stopped['payload']['disposition'],'invalidated')
        decision=h.model._decision
        self.assertEqual(h.model.resolve(h.model._head)['payload']['disposition'],'invalidated')
        self.assertEqual(h.model.resolve(issued['decision'])['payload']['outcome'],'approved')
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'])

        # Separately retain the non-capacity no-revival assertion: one issue,
        # one adverse inspection and one replacement fit the finite journal.
        h=Harness(self.chain);issued=h.apply();self.grants_false(issued)
        q=h.envelope('inspect');bundle=h.bundle(q)
        bundle['members'][0]['inspections'].pop()
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=bundle,**h.live)
        self.assertTrue(h.model._invalidated)
        proof=h.model.resolve(h.model._activation_latest)['payload']
        self.assertEqual(proof['status'],'unknown')
        self.assertFalse(h.model._closed)
        h.model=v.Model(h.config,h.model.history())
        replacement=h.apply('replace')
        self.assertEqual(replacement['status'],'unresolved')
        self.assertFalse(h.model._closed)
        self.assertNotEqual(replacement['decision'],issued['decision'])
        self.assertEqual(h.model.resolve(issued['decision'])['payload']['outcome'],'approved')
        self.grants_false(replacement)

    def test_crash_windows_replay_and_explicit_authorized_successor(self):
        h=self.h;q=h.envelope();bundle=h.bundle(q)
        with self.assertRaises(v.SimulatedCrash) as stopped:h.model.apply(q,activation=bundle,fail_at='before_commit',**h.live)
        self.assertFalse(stopped.exception.committed);self.assertIsNone(h.model._decision)
        self.assertEqual(len(h.model.history()),1)
        self.assertEqual(v.history_codec.unpack(h.model.carriage(),v.history_codec.context(h.config)),h.model.history())
        with self.assertRaises(v.SimulatedCrash) as committed:h.model.apply(q,activation=bundle,fail_at='after_commit',**h.live)
        self.assertTrue(committed.exception.committed)
        replay=h.model.apply(q);self.assertEqual(replay['status'],'approved');self.assertIsNone(replay['receipt']);self.assertTrue(replay['historical_replay'])
        old=replay['decision'];h.apply('revoke');self.assertTrue(h.model._invalidated)
        replacement=h.apply('replace');self.assertEqual(replacement['status'],'approved')
        self.assertNotEqual(replacement['decision'],old)
        self.assertEqual(h.model.resolve(old)['payload']['outcome'],'approved')
        self.assertEqual(h.model.apply(q),replay)
        self.assertTrue(v.u.m.same(v.Model(h.config,carriage=h.model.carriage()).snapshot(),h.model.snapshot()))
        changed=copy.deepcopy(q);changed['data']['reason']['digest']=v.digest('conflict')
        with self.assertRaises(v.Rejection):h.model.apply(changed)

    def test_owner_prefix_rollback_and_tampered_reconstruction(self):
        h=self.h;q=h.envelope();base=h.bundle(q)
        current=v.u.Model(base['model'].config['native'],base['model'].history())
        current.observe(base['envelope'],members=base['members'])
        extended=dict(base,model=current)
        h.model.observe(q,activation=extended)
        with self.assertRaises(v.u.ERRORS) as rollback:h.model.observe(q,activation=base)
        self.assertEqual(rollback.exception.code,'activation-owner-rollback')
        row=h.model.resolve(h.model._activation_latest);row['payload']['status']='unknown'
        self.assertNotEqual(row,h.model.resolve(h.model._activation_latest))
        history=h.model.history();history[0]['proof']['command']=v.u.digest('tampered')
        with self.assertRaises(v.u.ERRORS):v.Model(h.config,history)
        # Transport-valid re-encoding of an altered proof still runs native replay.
        wire=v.history_codec.pack(history,v.history_codec.context(h.config),closing=True)
        with self.assertRaises(v.u.ERRORS):v.Model(h.config,carriage=wire)

    def test_harness_templates_do_not_share_mutable_proofs(self):
        other=Harness(self.chain)
        assert_independent_harness_templates(self.h,other)
        other.data['gate']['status']='unresolved'
        self.assertEqual(self.h.data['gate']['status'],'passed')
        self.assertEqual(self.chain.projection_template['gate']['status'],'passed')

    def test_live_evidence_loss_during_inspect_stops_after_restoration(self):
        h=self.h;h.apply();checked=h.apply('inspect')
        source=next(iter(h.chain.readiness_sources.values()))
        path=v.Path(source['path']);hidden=path.with_name(path.name+'.ct72-hidden')
        path.rename(hidden)
        try:
            with self.assertRaises((*v.u.ERRORS,v.Rejection,OSError)):
                h.apply('inspect')
            self.assertTrue(h.model._invalidated)
        finally: hidden.rename(path)
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'])
        self.assertTrue(h.model._invalidated)

    def test_actual_current_environment_revocation_stops_after_restoration(self):
        h=self.h;h.apply();checked=h.apply('inspect')
        env=copy.copy(self.chain.environment)
        env.model=v.e.Model(env.config,env.model.history())
        revoked=env.model.apply(env.envelope('revoke',now=self.chain.now))
        self.assertTrue(revoked['applied'])
        original=h.live['readiness']['live']
        h.live['readiness']['live']=dict(original,environment=env.model)
        try:
            with self.assertRaises((*v.u.ERRORS,v.Rejection)):
                h.apply('inspect')
            self.assertTrue(h.model._invalidated)
        finally:h.live['readiness']['live']=original
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'])
        self.assertTrue(h.model._invalidated)

    def test_genuine_set_successor_is_observed_before_old_owner_is_refused(self):
        h=self.h;h.apply();checked=h.apply('inspect')
        native=copy.copy(h.chain.set_harness)
        original=native.model
        native.model=v.u.Model(original.config['native'],original.history())
        native.builder=copy.copy(native.builder)
        native.enact('assemble',proposal=native.proposal(revision='2'))
        q=h.envelope('inspect');advanced=h.bundle(q)
        advanced['model']=native.model
        # Keep the old deployment binding: a successor set requires a new
        # deployment/qualification/Evaluation chain, never silent replacement.
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=advanced,**h.live)
        self.assertTrue(h.model._invalidated)
        observed=h.model.resolve(h.model._activation_latest)['payload']
        self.assertEqual(observed['issue'],'deployment-activation-exact')
        self.assertEqual(observed['status'],'unknown')
        with self.assertRaises(v.u.ERRORS) as rollback:
            h.model.observe(h.envelope('inspect'),activation=h.bundle())
        self.assertEqual(rollback.exception.code,'activation-owner-rollback')
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'])

    def test_restoration_rechecks_set_tick_action_proposal_and_context(self):
        h=self.h;q=h.envelope();h.model.observe(q,activation=h.bundle(q))
        original=h.model.history()
        for case in ('tick','action','proposal','actor'):
            history=copy.deepcopy(original);event=history[0]
            if case=='tick':
                event['request']['now']+=1;event['proof']['now']+=1
                event['proof']['command']=v.u.digest(event['request'])
            elif case=='action':event['proof']['envelope']['request']['action']='assemble'
            elif case=='proposal':event['proof']['envelope']['request']['data']['proposal']['digest']=v.digest('wrong')
            else:event['proof']['config']['actor']['kind']='client_application'
            with self.subTest(case=case),self.assertRaises((*v.u.ERRORS,v.Rejection)):
                v.Model(h.config,history)

    def test_missing_member_is_unknown_not_a_synthetic_positive(self):
        for omitted in (0,1):
            h=Harness(self.chain);q=h.envelope();bundle=h.bundle(q);bundle['members'].pop(omitted)
            result=h.model.apply(q,activation=bundle,**h.live)
            self.assertEqual(result['status'],'unresolved');self.grants_false(result)

    def test_current_leaf_dependency_disable_cannot_restore_old_eligibility(self):
        h=self.h;original=self.chain.pair.leaf
        changed=copy.copy(original)
        changed.mod=v.u.l.Model('module',original.mod.config['native'],
            seed=original.mod.config['seed'],history=original.mod.history())
        changed.mod_builder=copy.copy(original.mod_builder);changed.mod_builder.m=changed.mod.native()
        installed=changed.mod._owner._installed
        admission=changed.mod._owner._resolve(installed)['admission']
        _,_,disabled=changed.event('module','disable',dict(installation=installed,admission=admission))
        self.assertEqual(changed.module_outcome(disabled),'disabled')
        issued=h.apply();q=h.envelope('inspect')
        set_q=copy.deepcopy(self.chain.set_envelope_template)
        members=self.chain.set_harness.bundles(set_q,leaf=changed)
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=h.bundle(q,members=members),**h.live)
        self.assertTrue(h.model._invalidated)
        observed=h.model.resolve(h.model._activation_latest)['payload']
        self.assertEqual(observed['status'],'unknown')
        self.assertNotEqual(observed['reading']['members'],[])
        h.model=v.Model(h.config,h.model.history())
        # Independent replay branch: returning to the original shorter Leaf
        # journal must durably close, never turn rollback into a new decision.
        adverse=h.model.history();stale=v.Model(h.config,adverse)
        stale_request=h.envelope('replace')
        with self.assertRaises(v.u.ERRORS) as rollback:
            stale.apply(stale_request,activation=h.bundle(stale_request),**h.live)
        self.assertEqual(rollback.exception.code,'owner-history-rollback')
        self.assertTrue(stale._closed);self.assertTrue(stale._invalidated)
        closed_history=stale.history()
        self.assertTrue(v.u.m.same(closed_history[:-1],adverse))
        self.assertEqual(closed_history[-1],dict(kind='ct72-capacity-closed',now=self.chain.now,reason='current-proof'))
        closed=v.Model(h.config,carriage=stale.carriage())
        self.assertTrue(v.u.m.same(closed.snapshot(),stale.snapshot()))
        self.assertTrue(closed._closed);self.assertTrue(closed._invalidated)
        self.assertEqual(closed.resolve(issued['decision'])['payload']['outcome'],'approved')
        with self.assertRaises(v.Rejection) as retry:closed.observe(stale_request)
        self.assertEqual(retry.exception.code,'owner-closed')

        # Keep the original no-revival assertion with a freshly read current
        # disabled Leaf, rather than substituting the old shorter owner log.
        q=h.envelope('replace');set_q=copy.deepcopy(self.chain.set_envelope_template)
        current_members=self.chain.set_harness.bundles(set_q,leaf=changed)
        replacement=h.apply('replace',envelope=q,activation=h.bundle(q,members=current_members,set_envelope=set_q))
        self.assertFalse(h.model._closed)
        self.assertEqual(replacement['status'],'unresolved')
        self.assertNotEqual(replacement['decision'],issued['decision'])
        self.assertEqual(h.model.resolve(issued['decision'])['payload']['outcome'],'approved')
        self.grants_false(replacement)

    def test_ordinary_staging_failure_after_unknown_read_closes_before_and_after_approval(self):
        original=v.Model._proof
        original_observe=v.Model._observe_event
        for approved,codec_fault in ((False,False),(True,False),(False,True),(True,True)):
            h=Harness(self.chain)
            if approved:h.apply()
            q=h.envelope('inspect' if approved else 'issue')
            bundle=h.bundle(q);bundle['members'][0]['inspections'].pop()
            readings=[]
            def fresh(owner,*args):
                proof=original(owner,*args);readings.append(proof['status']);return proof
            def staging(owner,event):
                if event['request']['idempotency']==q['request']['idempotency']:
                    raise RuntimeError('proof staging fault')
                return original_observe(owner,event)
            original_pack=v.history_codec.pack
            owner_context=v.history_codec.context(h.config)
            def failed_pack(events,context,**kwargs):
                if context==owner_context and events and events[-1].get('kind')=='ct72-activation-observation' and events[-1]['request']['idempotency']==q['request']['idempotency']:
                    raise RuntimeError('proof staging fault')
                return original_pack(events,context,**kwargs)
            with patch.object(v.Model,'_proof',fresh),patch.object(v.Model,'_observe_event',original_observe if codec_fault else staging),patch.object(v.history_codec,'pack',failed_pack if codec_fault else original_pack):
                with self.assertRaisesRegex(RuntimeError,'proof staging fault'):
                    h.model.apply(q,activation=bundle,**h.live)
            self.assertEqual(readings,['unknown'])
            self.assertTrue(h.model._closed)
            if approved:self.assertTrue(h.model._invalidated)
            else:self.assertIsNone(h.model._decision)
            history=h.model.history()
            self.assertEqual(history[-1]['reason'],'current-proof')
            restored=v.Model(h.config,history)
            self.assertTrue(v.u.m.same(restored.snapshot(),h.model.snapshot()))
            self.assertTrue(v.u.m.same(v.Model(h.config,carriage=h.model.carriage()).snapshot(),h.model.snapshot()))
            with self.assertRaises(v.Rejection):restored.apply(q,activation=h.bundle(q),**h.live)

    def test_ordinary_reader_failure_and_base_interruption_have_distinct_semantics(self):
        h=self.h;q=h.envelope();bundle=h.bundle(q)
        with patch.object(v.u.Model,'_read',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):h.model.apply(q,activation=bundle,**h.live)
        self.assertFalse(h.model._closed);self.assertEqual(h.model.history(),[])
        with patch.object(v.u.Model,'_read',side_effect=OSError('current proof unavailable')):
            with self.assertRaisesRegex(OSError,'current proof unavailable'):h.model.apply(q,activation=bundle,**h.live)
        self.assertTrue(h.model._closed)
        self.assertEqual(h.model.history()[-1]['reason'],'current-proof')
        self.assertTrue(v.Model(h.config,h.model.history())._closed)

    def test_partial_member_reduction_failure_cannot_discard_new_adverse_source(self):
        h=self.h;q=h.envelope();first=h.bundle(q)
        # B's newer protected source is unknown, never a synthetic permit.
        # It is knowledge held by this consumer but not the unchanged producer.
        newer_b=self.advance_unknown(first,1)
        observed=h.model.observe(q,activation=first)
        self.assertEqual(observed['payload']['status'],'unknown')
        self.assertIn(newer_b, [source for known in h.model._activation_states.values()
            for member in known['_members'].values() for source in member['_heads'].values()])
        # Native CT71 can read A's newer unknown source with old B. Consumer
        # replay first sees A then rejects B's rollback. The entire consumer
        # must close rather than retaining only proposal-local invalidity.
        q=h.envelope();second=h.bundle(q);self.advance_unknown(second,0)
        with self.assertRaises(v.u.ERRORS) as error:h.model.observe(q,activation=second)
        self.assertEqual(error.exception.code,'source-rollback')
        self.assertTrue(h.model._closed)
        history=h.model.history();self.assertEqual(history[-1]['reason'],'current-proof')
        restored=v.Model(h.config,history)
        self.assertTrue(v.u.m.same(restored.snapshot(),h.model.snapshot()))
        with self.assertRaises(v.Rejection) as closed:restored.observe(q,activation=h.bundle(q))
        self.assertEqual(closed.exception.code,'owner-closed')

    def test_partial_native_private_read_failure_closes_without_complete_reading(self):
        h=self.h;q=h.envelope();first=h.bundle(q);self.advance_unknown(first,1)
        producer=v.u.Model(first['model'].config['native'],first['model'].history())
        observed=producer.observe(first['envelope'],members=first['members'])
        self.assertEqual(observed['payload']['status'],'unknown')
        second=h.bundle(q);second['model']=producer
        newer_a=self.advance_unknown(second,0)
        original=v.u._MemberState._source;adverse=[]
        def traced(member,role,source,outcome):
            if source==newer_a and outcome=='unknown':adverse.append(source)
            return original(member,role,source,outcome)
        with patch.object(v.u._MemberState,'_source',traced):
            with self.assertRaises(v.u.ERRORS) as failure:h.model.observe(q,activation=second)
        self.assertEqual(failure.exception.code,'source-rollback')
        self.assertIn(newer_a,adverse)
        self.assertTrue(h.model._closed);self.assertIsNone(h.model._decision)
        self.assertIsNone(h.model._activation_latest)
        history=h.model.history();self.assertEqual(history,[dict(kind='ct72-capacity-closed',now=self.chain.now,reason='current-proof')])
        restored=v.Model(h.config,history);self.assertTrue(restored._closed)
        with self.assertRaises(v.Rejection) as retry:restored.observe(q,activation=h.bundle(q))
        self.assertEqual(retry.exception.code,'owner-closed')

    def test_exhausted_ordinary_budget_latches_reserved_stop(self):
        h=self.h;h.apply();checked=h.apply('inspect')
        original=v.history_room; threshold=len(h.model.history())
        def exhausted(history,envelope,action):
            # Fault injection at the ordinary budget predicate only; the real
            # history is intact and the final stop must use the original bound.
            return original(history,envelope,action) if action=='invalidate' or len(history)<threshold else False
        q=h.envelope('inspect');adverse=h.bundle(q)
        adverse['members'][0]['inspections'].pop()
        with patch.object(v,'history_room',exhausted):
            with self.assertRaises(v.Rejection):h.model.apply(q,activation=adverse,**h.live)
        self.assertTrue(h.model._invalidated)
        self.assertTrue(h.model._closed)
        self.assertEqual(h.model.resolve(h.model._head)['payload']['disposition'],'invalidated')
        history=h.model.history()
        self.assertEqual(history[-1]['kind'],'ct72-capacity-closed')
        restored=v.Model(h.config,history)
        self.assertTrue(v.u.m.same(restored.snapshot(),h.model.snapshot()))
        h.model=restored
        with self.assertRaises(v.Rejection) as error:h.apply('replace')
        self.assertEqual(error.exception.code,'owner-closed')
        rollback=copy.deepcopy(history);rollback[-1]['now']-=1
        with self.assertRaises(v.Rejection):v.Model(h.config,rollback)
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'])
        large=[None]*180000
        self.assertFalse(original([],large,'observe'))
        self.assertTrue(original([],large,'invalidate'))

    def test_action_budget_after_observation_uses_reserved_stop(self):
        h=self.h;h.apply();checked=h.apply('inspect')
        original=v.history_room; threshold=len(h.model.history())
        def no_action_room(history,envelope,action):
            if action=='inspect' and len(history)>=threshold:return False
            return original(history,envelope,action)
        with patch.object(v,'history_room',no_action_room):
            with self.assertRaises(v.Rejection):h.apply('inspect')
        self.assertTrue(h.model._invalidated)
        history=h.model.history()
        self.assertEqual(len(history),threshold+2)
        self.assertEqual(history[-2]['kind'],'ct72-activation-observation')
        self.assertEqual(history[-1]['kind'],'ct72-capacity-closed')
        self.assertTrue(h.model._closed)
        self.assertEqual(h.model.resolve(h.model._head)['payload']['disposition'],'invalidated')
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'])

    def test_old_owner_configuration_and_closed_shapes(self):
        h=self.h;cfg=copy.deepcopy(h.config);cfg['inputs']['encoding']='veronica-ct55-production-jcs-v1'
        with self.assertRaises(v.Rejection):v.Model(cfg)
        q=h.envelope();q['data']['traffic_started']=True
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=h.bundle(),**h.live)
        self.assertIsNone(h.model._decision)


if __name__=='__main__': unittest.main()
