"""CT70 finite owner joins; function-only vectors are not live proof."""
import copy
import unittest
from unittest.mock import patch

import validate_production_activation as v
from fixtures import Harness, shared_chain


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
        ref=dict(kind='formal-activation-set',owner=v.u.f.OWNER,id='set',revision='1',digest=v.digest('set'))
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


class ConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.chain=shared_chain()

    def setUp(self): self.h=Harness(self.chain)

    def grants_false(self,result):
        for name in v.NO_GRANTS:self.assertFalse(result[name],name)

    def test_actual_nonempty_qualification_evaluation_readiness_and_approval(self):
        h=self.h; c=self.chain
        self.assertEqual(c.deployment_doc['content']['formal_activation']['ref'],c.set_ref)
        self.assertEqual(c._rows['DeploymentQualificationGate']['assessment']['predecessors'][0]['result'],c.module_gate_result)
        self.assertEqual(c.evaluation_subject['content']['formal_activation'],c.formal_activation)
        self.assertNotEqual(c.environment_ref,c.set_model.resolve(c.set_ref)['environment'])
        issued=h.apply(); self.assertEqual(issued['status'],'approved');self.grants_false(issued)
        inspected=h.apply('inspect');self.assertEqual(inspected['status'],'approved')
        used=h.consume(inspected['receipt']);self.assertEqual(used['status'],'approved');self.grants_false(used)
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
        with self.assertRaises(v.u.ERRORS):h.model.apply(q,activation=bundle,**h.live)
        self.assertIsNone(h.model._decision)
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
        replacement=h.apply('replace')
        self.assertEqual(replacement['status'],'unresolved')
        self.grants_false(replacement)

    def test_crash_windows_replay_and_explicit_authorized_successor(self):
        h=self.h;q=h.envelope();bundle=h.bundle(q)
        with self.assertRaises(v.SimulatedCrash) as stopped:h.model.apply(q,activation=bundle,fail_at='before_commit',**h.live)
        self.assertFalse(stopped.exception.committed);self.assertIsNone(h.model._decision)
        self.assertEqual(len(h.model.history()),1)
        with self.assertRaises(v.SimulatedCrash) as committed:h.model.apply(q,activation=bundle,fail_at='after_commit',**h.live)
        self.assertTrue(committed.exception.committed)
        replay=h.model.apply(q);self.assertEqual(replay['status'],'approved');self.assertIsNone(replay['receipt'])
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

    def test_old_owner_configuration_and_closed_shapes(self):
        h=self.h;cfg=copy.deepcopy(h.config);cfg['inputs']['encoding']='veronica-ct55-production-jcs-v1'
        with self.assertRaises(v.Rejection):v.Model(cfg)
        q=h.envelope();q['data']['traffic_started']=True
        with self.assertRaises(v.Rejection):h.model.apply(q,activation=h.bundle(),**h.live)
        self.assertIsNone(h.model._decision)


if __name__=='__main__': unittest.main()
