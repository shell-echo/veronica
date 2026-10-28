"""CT70 finite owner joins; function-only vectors are not live proof."""
import copy
import unittest
from unittest.mock import patch

import validate_production_activation as v
from fixtures import (Harness, shared_chain, assert_independent_harness_templates,
                      environment_fixture, ref)


class PredicateTests(unittest.TestCase):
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

    def test_capacity_closure_before_first_approval_is_durable(self):
        env=environment_fixture.Builder(name='ct70-capacity-empty',usage='deployment')
        config=dict(owner=v.OWNER,owner_id='ct70-capacity-empty',
            **{name:copy.deepcopy(env.config[name]) for name in ('actor','scope','lineage','purpose')},inputs=v.inputs())
        model=v.Model(config);model._capacity_stop(2)
        history=model.history()
        self.assertEqual(history,[dict(kind='ct70-capacity-closed',now=2)])
        restored=v.Model(config,history)
        self.assertTrue(restored._capacity_closed)
        self.assertTrue(v.u.m.same(restored.snapshot(),model.snapshot()))
        with self.assertRaises(v.Rejection) as error:restored.observe({})
        self.assertEqual(error.exception.code,'owner-capacity-closed')
        for changed in ([*history,*history],[dict(history[0],extra=True)]):
            with self.assertRaises(v.Rejection):v.Model(config,changed)

    def test_complete_qualification_mapping_retains_ref_and_payload(self):
        member=dict(activation=dict(ref=v.u.c.record('provider-activation-decision','native',{})['ref']),
                    admission=v.u.c.record('formal-admission','admit',{})['ref'])
        body=dict(issuer=v.u.f.OWNER,purpose='formal',members=[member])
        native=v.u.c.record('formal-activation-set','set',body)['ref']
        module=ref('module-subject','actual-module')
        payload=dict(state='known',activation_set=v.set_projection(native,body)['ref'],
            members=[dict(activation=v.member_projection(native,member)['ref'],
                          admission=v.admission_projection(native,member,module),module=module)])
        mapping=v.g.mapping_projection('gate-module-map','BP02 Formal Admission Authority','mapping',payload)
        v.qualification_member_mapping(mapping,native,body,module)
        for case in ('digest','member','owner','extra','payload-only'):
            changed=copy.deepcopy(mapping)
            if case=='digest':changed['ref']['digest']=v.digest('tampered')
            elif case=='member':
                substituted=copy.deepcopy(payload);substituted['members'][0]['module']=ref('module-subject','another-module')
                changed=v.g.mapping_projection('gate-module-map','BP02 Formal Admission Authority','mapping',substituted)
            elif case=='owner':changed['ref']['owner']='wrong-owner'
            elif case=='extra':changed['extra']=True
            else:changed.pop('ref')
            with self.subTest(case=case),self.assertRaises(v.Rejection):
                v.qualification_member_mapping(changed,native,body,module)

    def test_current_typed_environment_requires_exact_activation_fact(self):
        expected=ref('formal-activation-set','required-set',v.PROJECTION_OWNER)
        for case in ('exact','different','extra','unknown'):
            with self.subTest(case=case):
                env=environment_fixture.Builder(name='ct70-fact-'+case,usage='deployment')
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


class ConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.chain=shared_chain()

    def setUp(self): self.h=Harness(self.chain)

    def grants_false(self,result):
        for name in v.NO_GRANTS:self.assertFalse(result[name],name)

    def test_actual_nonempty_qualification_evaluation_readiness_and_approval(self):
        h=self.h; c=self.chain
        body=c.set_model.resolve(c.set_ref);projection=v.set_projection(c.set_ref,body)
        self.assertEqual(c.deployment_doc['content']['formal_activation']['ref'],projection['ref'])
        self.assertNotIn('owner',c.set_ref)
        self.assertEqual(projection['payload']['original_ref'],c.set_ref)
        self.assertEqual(projection['payload']['original_issuer'],v.u.f.OWNER)
        self.assertEqual(projection['payload']['original_set'],body)
        self.assertEqual(c._rows['DeploymentQualificationGate']['assessment']['predecessors'][0]['result'],c.module_gate_result)
        self.assertEqual(c.evaluation_subject['content']['formal_activation'],c.formal_activation)
        self.assertNotEqual(c.environment_ref,c.set_model.resolve(c.set_ref)['environment'])
        with patch.object(v,'deployment_environment_binding',wraps=v.deployment_environment_binding) as binding:
            issued=h.apply(); self.assertEqual(issued['status'],'approved');self.grants_false(issued)
            inspected=h.apply('inspect');self.assertEqual(inspected['status'],'approved')
            used=h.consume(inspected['receipt']);self.assertEqual(used['status'],'approved');self.grants_false(used)
            self.assertGreaterEqual(binding.call_count,3)
        self.assertNotEqual(used['receipt'],inspected['receipt'])
        with self.assertRaises(v.Rejection):h.consume(inspected['receipt'])
        row=h.model.resolve(issued['decision'])
        self.assertIsNotNone(row['payload']['activation_observation'])
        rebuilt=v.Model(h.config,h.model.history())
        self.assertTrue(v.u.m.same(rebuilt.snapshot(),h.model.snapshot()))

    def test_absent_current_set_proof_is_unresolved(self):
        h=self.h; q=h.envelope()
        result=h.model.apply(q,activation=None,**h.live)
        self.assertEqual(result['status'],'unresolved');self.grants_false(result)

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
        q=h.envelope();bundle=h.bundle(q);bundle['member']['inspections'].pop()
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
        bundle['member']['inspections'].pop()
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=bundle,**h.live)
        self.assertTrue(h.model._invalidated)
        proof=h.model.resolve(h.model._activation_latest)['payload']
        self.assertEqual(proof['status'],'unknown')
        self.assertTrue(h.model._activation_states)

    def test_same_tick_current_proof_loss_latches_stop_and_cannot_revive(self):
        h=self.h;h.apply();checked=h.apply('inspect')
        bundle=h.bundle();bundle['member']['inspections'].pop()
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'],activation=bundle)
        self.assertTrue(h.model._invalidated)
        stopped=h.model.resolve(h.model._head);self.assertEqual(stopped['payload']['disposition'],'invalidated')
        decision=h.model._decision
        # The fourth full observation reaches the real ordinary node/byte
        # budget. Its reserved closure must preserve the stop, not reopen it.
        with self.assertRaises(v.Rejection) as exhausted:h.apply('replace')
        self.assertEqual(exhausted.exception.code,'history-limit')
        self.assertTrue(h.model._capacity_closed)
        self.assertTrue(h.model._invalidated)
        self.assertEqual(h.model._decision,decision)
        self.assertEqual(h.model.resolve(h.model._head),stopped)
        history=h.model.history()
        self.assertEqual(history[-1]['kind'],'ct70-capacity-closed')
        restored=v.Model(h.config,history)
        self.assertTrue(v.u.m.same(restored.snapshot(),h.model.snapshot()))
        h.model=restored
        with self.assertRaises(v.Rejection) as closed:h.apply('replace')
        self.assertEqual(closed.exception.code,'owner-capacity-closed')
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'])
        self.assertTrue(h.model._capacity_closed)
        self.assertEqual(h.model._decision,decision)
        self.assertEqual(h.model.resolve(h.model._head),stopped)

        # Separately retain the non-capacity no-revival assertion: one issue,
        # one adverse inspection and one replacement fit the finite journal.
        h=Harness(self.chain);issued=h.apply();self.grants_false(issued)
        q=h.envelope('inspect');bundle=h.bundle(q)
        bundle['member']['inspections'].pop()
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=bundle,**h.live)
        self.assertTrue(h.model._invalidated)
        proof=h.model.resolve(h.model._activation_latest)['payload']
        self.assertEqual(proof['status'],'unknown')
        self.assertFalse(h.model._capacity_closed)
        h.model=v.Model(h.config,h.model.history())
        replacement=h.apply('replace')
        self.assertEqual(replacement['status'],'unresolved')
        self.assertFalse(h.model._capacity_closed)
        self.assertNotEqual(replacement['decision'],issued['decision'])
        self.assertEqual(h.model.resolve(issued['decision'])['payload']['outcome'],'approved')
        self.grants_false(replacement)

    def test_crash_windows_replay_and_explicit_authorized_successor(self):
        h=self.h;q=h.envelope();bundle=h.bundle(q)
        with self.assertRaises(v.SimulatedCrash) as stopped:h.model.apply(q,activation=bundle,fail_at='before_commit',**h.live)
        self.assertFalse(stopped.exception.committed);self.assertIsNone(h.model._decision)
        self.assertEqual(len(h.model.history()),1)
        with self.assertRaises(v.SimulatedCrash) as committed:h.model.apply(q,activation=bundle,fail_at='after_commit',**h.live)
        self.assertTrue(committed.exception.committed)
        replay=h.model.apply(q);self.assertEqual(replay['status'],'approved');self.assertIsNone(replay['receipt']);self.assertTrue(replay['historical_replay'])
        old=replay['decision'];h.apply('revoke');self.assertTrue(h.model._invalidated)
        replacement=h.apply('replace');self.assertEqual(replacement['status'],'approved')
        self.assertNotEqual(replacement['decision'],old)
        self.assertEqual(h.model.resolve(old)['payload']['outcome'],'approved')
        self.assertEqual(h.model.apply(q),replay)
        changed=copy.deepcopy(q);changed['data']['reason']['digest']=v.digest('conflict')
        with self.assertRaises(v.Rejection):h.model.apply(changed)

    def test_owner_prefix_rollback_and_tampered_reconstruction(self):
        h=self.h;q=h.envelope();base=h.bundle(q)
        current=v.u.Model(base['model'].config['native'],base['model'].history())
        current.observe(base['envelope'],member=base['member'])
        extended=dict(base,model=current)
        h.model.observe(q,activation=extended)
        with self.assertRaises(v.u.ERRORS) as rollback:h.model.observe(q,activation=base)
        self.assertEqual(rollback.exception.code,'activation-owner-rollback')
        row=h.model.resolve(h.model._activation_latest);row['payload']['status']='unknown'
        self.assertNotEqual(row,h.model.resolve(h.model._activation_latest))
        history=h.model.history();history[0]['proof']['command']=v.u.digest('tampered')
        with self.assertRaises(v.u.ERRORS):v.Model(h.config,history)

    def test_harness_templates_do_not_share_mutable_proofs(self):
        other=Harness(self.chain)
        assert_independent_harness_templates(self.h,other)
        other.data['gate']['status']='unresolved'
        self.assertEqual(self.h.data['gate']['status'],'passed')
        self.assertEqual(self.chain.projection_template['gate']['status'],'passed')

    def test_live_evidence_loss_during_inspect_stops_after_restoration(self):
        h=self.h;h.apply();checked=h.apply('inspect')
        source=next(iter(h.chain.readiness_sources.values()))
        path=v.Path(source['path']);hidden=path.with_name(path.name+'.ct70-hidden')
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
        h=self.h;q=h.envelope();bundle=h.bundle(q);bundle['member']=None
        result=h.model.apply(q,activation=bundle,**h.live)
        self.assertEqual(result['status'],'unresolved');self.grants_false(result)

    def test_exhausted_ordinary_budget_latches_reserved_stop(self):
        h=self.h;h.apply();checked=h.apply('inspect')
        original=v.history_room; threshold=len(h.model.history())
        def exhausted(history,envelope,action):
            # Fault injection at the ordinary budget predicate only; the real
            # history is intact and the final stop must use the original bound.
            return original(history,envelope,action) if action=='invalidate' or len(history)<threshold else False
        q=h.envelope('inspect');adverse=h.bundle(q)
        adverse['member']['inspections'].pop()
        with patch.object(v,'history_room',exhausted):
            with self.assertRaises(v.Rejection):h.model.apply(q,activation=adverse,**h.live)
        self.assertTrue(h.model._invalidated)
        self.assertTrue(h.model._capacity_closed)
        self.assertEqual(h.model.resolve(h.model._head)['payload']['disposition'],'invalidated')
        history=h.model.history()
        self.assertEqual(history[-1]['kind'],'ct70-capacity-closed')
        restored=v.Model(h.config,history)
        self.assertTrue(v.u.m.same(restored.snapshot(),h.model.snapshot()))
        h.model=restored
        with self.assertRaises(v.Rejection) as error:h.apply('replace')
        self.assertEqual(error.exception.code,'owner-capacity-closed')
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
        self.assertEqual(history[-2]['kind'],'ct70-activation-observation')
        self.assertEqual(history[-1]['kind'],'ct70-capacity-closed')
        self.assertTrue(h.model._capacity_closed)
        self.assertEqual(h.model.resolve(h.model._head)['payload']['disposition'],'invalidated')
        with self.assertRaises(v.Rejection):h.consume(checked['receipt'])

    def test_old_owner_configuration_and_closed_shapes(self):
        h=self.h;cfg=copy.deepcopy(h.config);cfg['inputs']['encoding']='veronica-ct55-production-jcs-v1'
        with self.assertRaises(v.Rejection):v.Model(cfg)
        q=h.envelope();q['data']['traffic_started']=True
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=h.bundle(),**h.live)
        self.assertIsNone(h.model._decision)


if __name__=='__main__': unittest.main()
