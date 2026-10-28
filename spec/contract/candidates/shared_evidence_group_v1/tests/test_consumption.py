"""Actual CT73 two-member chain and failure boundaries, separate aggregate per case."""
import copy
import unittest
from unittest.mock import patch
import graph as v
import fixture
import lifecycle_fixture

class ConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.pair=fixture.shared().pair
    def setUp(self):self.h=fixture.Harness(self.pair)
    def no_grants(self,result):
        for name in v.NO_GRANTS:
            if name not in ('fixture_current','historical_replay'):self.assertFalse(result[name],name)
    def decision(self,result):return self.h.model.resolve(result['decision'])

    def test_actual_two_members_dependency_and_fresh_consumption(self):
        h=self.h
        root=self.pair.root;leaf=self.pair.leaf
        self.assertIs(root.formal.chain,leaf.formal.chain)
        self.assertNotEqual(root.formal.module_ref,leaf.formal.module_ref)
        self.assertNotEqual(root.formal.module_adapter.model.config['owner_id'],leaf.formal.module_adapter.model.config['owner_id'])
        self.assertNotEqual(root.formal.module_adapter.model._head['id'],leaf.formal.module_adapter.model._head['id'])
        self.assertNotEqual(root.admission,leaf.admission)
        self.assertEqual(root.formal.module_document['content']['dependencies'],[leaf.formal.module_ref])
        self.assertEqual(leaf.formal.module_document['content']['dependencies'],[])
        parsed=v.dependency.read_package(root.formal.native_proof,root.formal.native_package['ref'])
        binding=parsed['bindings']['bindings'][0]
        self.assertEqual(binding['target_package'],leaf.formal.native_package['ref'])
        self.assertEqual(binding['target_subject'],leaf.formal.module_ref)
        q,o,r=h.enact();self.assertTrue(r['fixture_current']);self.no_grants(r)
        record=h.model.resolve(h.model._owner._set_revision)
        self.assertEqual(len(record['members']),2)
        self.assertEqual(sum(len(x['dependencies']) for x in record['members']),1)
        self.assertEqual(record['required_instances'],[x['instance'] for x in record['members']])
        self.assertEqual(record['admissions'],v.m.ordered([leaf.admission,root.admission]))
        q2,o2,r2=h.enact('consume');self.assertTrue(r2['fixture_current']);self.no_grants(r2)
        self.assertNotEqual(o['ref'],o2['ref'])
        self.assertEqual(h.model.resolve(r2['decision'])['outcome'],'current')
        restored=v.Model(h.config,h.model.history())
        self.assertTrue(v.m.same(restored.snapshot(),h.model.snapshot()))

    def test_actual_admission_binds_full_effective_proof_and_rejects_detachment(self):
        for member in (self.pair.leaf,self.pair.root):
            owner=member.formal.model
            command=member.formal_envelope['request']
            effective=owner._owner._proofs[v.f.command_digest(owner._owner.config_digest,command)]
            fact=owner.resolve(member.admission)
            self.assertEqual(fact['bp05'],v.a.proof_binding(effective))
            for field in ('digest','length','proof'):
                bad=copy.deepcopy(owner)
                if field=='proof':
                    bad._owner._proofs[v.f.command_digest(bad._owner.config_digest,command)]['issues'].append('detached')
                else:
                    binding=bad._owner._records[v.c.key(member.admission)]['payload']['bp05']
                    binding[field]='sha256:'+'0'*64 if field=='digest' else binding[field]+1
                with self.subTest(member=member.formal.name,field=field),self.assertRaises(v.a.ERRORS):bad._integrity()

    def test_missing_member_unknown_dominates_conclusive_refusal(self):
        for missing in ('leaf','root'):
            h=fixture.Harness(self.pair);q=h.envelope(outcomes={'authorization':'refuse'})
            members=h.bundles(q,missing=(missing,))
            o=h.model.observe(q,members=members);r=h.model.apply(q,o['ref'],members=members)
            self.assertFalse(r['fixture_current']);self.no_grants(r)
            self.assertEqual(h.model.resolve(r['decision'])['outcome'],'unresolved')
            self.assertIsNone(h.model._owner._set_revision)

    def test_caller_edge_and_member_omission_cannot_replace_package_facts(self):
        for case in ('reverse','missing','duplicate','physical-as-native'):
            h=fixture.Harness(self.pair);p=h.proposal();body=p['payload']
            root=next(x for x in body['members'] if x['dependencies'])
            leaf=next(x for x in body['members'] if not x['dependencies'])
            if case=='reverse':root['dependencies']=[];leaf['dependencies']=[root['package']]
            elif case=='missing':body['members']=[leaf];body['required_instances']=[leaf['instance']]
            elif case=='duplicate':body['members']=[leaf,leaf];body['required_instances']=[leaf['instance'],leaf['instance']]
            else:root['dependencies']=[self.pair.leaf.formal.module_ref]
            p=v.c.record('formal-activation-set-proposal',h.config['owner_id'],body)
            q=h.envelope(proposal=p)
            with self.subTest(case=case),self.assertRaises(v.ERRORS):h.model.observe(q,members=h.bundles(q))
            self.assertIsNone(h.model._owner._set_revision)

    def test_actual_target_registration_substitution_is_not_formal_proof(self):
        h=self.h;q=h.envelope();members=h.bundles(q)
        root=next(x for x in members if x['module'].config['native']['module_id'].endswith('root'))
        root['formal']=dict(root['formal']);root['formal']['module']=dict(root['formal']['module'])
        targets=copy.deepcopy(root['formal']['module']['dependency_packages'])
        targets[0]['proof']=copy.deepcopy(self.pair.root.formal.native_proof)
        root['formal']['module']['dependency_packages']=targets
        with self.assertRaises(v.ERRORS):h.model.observe(q,members=members)
        self.assertTrue(h.model._closed);self.assertIsNone(h.model._owner._set_revision)
        restored=v.Model(h.config,h.model.history());self.assertTrue(restored._closed)

    def test_current_dependency_disable_and_old_owner_rollback(self):
        h=self.h;original=self.pair.leaf
        changed=copy.copy(original)
        changed.mod=v.l.Model('module',original.mod.config['native'],seed=original.mod.config['seed'],history=original.mod.history())
        changed.mod_builder=copy.copy(original.mod_builder);changed.mod_builder.m=changed.mod.native()
        installed=changed.mod._owner._installed
        admission=changed.mod._owner._resolve(installed)['admission']
        _,_,disabled=changed.event('module','disable',dict(installation=installed,admission=admission))
        self.assertEqual(changed.module_outcome(disabled),'disabled')
        # Keep the fixed proposal's original member identity. A disabled owner
        # cannot create a new positive projection, but its real current journal
        # and latest guards must reach the group reader for invalidation.
        q=h.envelope();members=h.bundles(q)
        instance=v.member_projection(original.mod,original.provider)['instance']
        row=next(x for x in members if x['instance']==instance)
        row['module']=changed.mod
        row['formal']=changed._formal_bundle('module',changed.mod.config['native'],v.formal_probe(changed.mod,q['request']['now']))
        for index,inspection in enumerate(row['inspections']):
            if inspection['payload']['owner_role']!='module':continue
            role=inspection['payload']['role'];native=changed.mod._owner
            guard=native._resolve(native._guard_heads[role])
            row['inspections'][index]=v.inspection(changed.mod,role,native._sources[role],guard['outcome'],h.config,q,q['request']['now'])
        # Root has one binding, so one malformed target reaches reference
        # validation rather than Leaf's zero-dependency arity rejection. Really
        # disable Root as well, making its own adverse read precede its bad ref
        # regardless of canonical member ordering. Keep the normal Leaf-only
        # case below and its original proposal/owners separate.
        broken=fixture.Harness(self.pair);bad_q=broken.envelope()
        self.assertEqual(bad_q,q)
        bad_members=[dict(x) for x in members]
        root=self.pair.root;bad_root=copy.copy(root)
        bad_root.mod=v.l.Model('module',root.mod.config['native'],seed=root.mod.config['seed'],history=root.mod.history())
        bad_root.mod_builder=copy.copy(root.mod_builder);bad_root.mod_builder.m=bad_root.mod.native()
        root_installed=bad_root.mod._owner._installed
        root_admission=bad_root.mod._owner._resolve(root_installed)['admission']
        _,_,root_disabled=bad_root.event('module','disable',dict(installation=root_installed,admission=root_admission))
        self.assertEqual(bad_root.module_outcome(root_disabled),'disabled')
        bad_row=next(x for x in bad_members if x['instance']!=instance)
        bad_row['module']=bad_root.mod
        bad_row['formal']=bad_root._formal_bundle('module',bad_root.mod.config['native'],v.formal_probe(bad_root.mod,bad_q['request']['now']))
        self.assertEqual(len(bad_row['formal']['module']['dependency_packages']),1)
        bad_row['formal']['module']=dict(bad_row['formal']['module'],dependency_packages=[dict(
            reference=copy.deepcopy(original.formal.module_ref),
            proof=copy.deepcopy(original.formal.native_proof))])
        bad_row['inspections']=list(bad_row['inspections'])
        for index,inspection in enumerate(bad_row['inspections']):
            if inspection['payload']['owner_role']!='module':continue
            role=inspection['payload']['role'];native=bad_root.mod._owner
            guard=native._resolve(native._guard_heads[role])
            bad_row['inspections'][index]=v.inspection(bad_root.mod,role,native._sources[role],guard['outcome'],broken.config,bad_q,bad_q['request']['now'])
        actual_chain=v._chain;adverse=[]
        def traced_chain(module,provider,selected=None):
            result=actual_chain(module,provider,selected)
            if module is bad_root.mod:adverse.append(result[2])
            return result
        with patch.object(v,'_chain',side_effect=traced_chain):
            with self.assertRaises(v.ERRORS) as malformed:
                broken.model.observe(bad_q,members=bad_members)
        self.assertEqual(malformed.exception.code,'dependency-native-ref-shape')
        self.assertIn(False,adverse)
        self.assertTrue(broken.model._closed)
        self.assertEqual(broken.model.history()[-1]['reason'],'current-proof')
        restored=v.Model(broken.config,broken.model.history())
        self.assertTrue(restored._closed)
        for owner in (broken.model,restored):
            with self.assertRaises(v.ERRORS) as retry:
                owner.observe(bad_q,members=broken.bundles(bad_q))
            self.assertEqual(retry.exception.code,'owner-closed')
            self.assertIsNone(owner._owner._set_revision)
        o=h.model.observe(q,members=members);r=h.model.apply(q,o['ref'],members=members)
        self.assertFalse(r['fixture_current']);self.assertEqual(self.decision(r)['outcome'],'unresolved')
        self.assertTrue(h.model._members)
        q2=h.envelope('consume')
        with self.assertRaises(v.ERRORS):h.model.observe(q2,members=h.bundles(q2))
        self.assertTrue(h.model._closed)
        self.assertTrue(v.Model(h.config,h.model.history())._closed)

    def test_unapplied_adverse_proposal_stays_invalid_and_explicit_successor(self):
        h=self.h;q=h.envelope();members=h.bundles(q);members[0]['inspections'].pop()
        o=h.model.observe(q,members=members)
        self.assertEqual(o['payload']['status'],'unknown')
        # Restoration of a complete proof cannot fix this observed proposal.
        self.assertEqual(h.model._read(q,h.bundles(q))['status'],'unknown')
        r=h.model.apply(q,o['ref'],members=members);self.assertFalse(r['fixture_current'])
        next_q=h.envelope(proposal=h.proposal('2'));next_members=h.bundles(next_q)
        next_o=h.model.observe(next_q,members=next_members)
        next_r=h.model.apply(next_q,next_o['ref'],members=next_members)
        self.assertTrue(next_r['fixture_current']);self.no_grants(next_r)
        self.assertEqual(h.model.resolve(r['decision'])['outcome'],'unresolved')
        self.assertNotEqual(next_r['decision'],r['decision'])

    def test_stale_cas_and_denied_authorization_retain_member_observation(self):
        h=self.h;q=h.envelope(expected=v.c.record('formal-admission-command','unrelated',{})['ref'])
        members=h.bundles(q);members[0]['inspections'].pop()
        o=h.model.observe(q,members=members)
        with self.assertRaises(v.ERRORS):h.model.apply(q,o['ref'],members=members)
        self.assertEqual(h.model._latest,o['ref']);self.assertTrue(h.model._invalid)
        self.assertIsNone(h.model._owner._set_revision)
        denied=fixture.Harness(self.pair);q=denied.envelope(outcomes={'authorization':'refuse'})
        members=denied.bundles(q);o=denied.model.observe(q,members=members)
        r=denied.model.apply(q,o['ref'],members=members)
        self.assertFalse(r['fixture_current']);self.no_grants(r)
        self.assertEqual(denied.model.resolve(r['decision'])['outcome'],'denied')
        self.assertTrue(denied.model._members)

    def test_crash_windows_historical_replay_and_detached_reconstruction(self):
        h=self.h;q=h.envelope();members=h.bundles(q);o=h.model.observe(q,members=members)
        with self.assertRaises(v.f.SimulatedCrash) as before:h.model.apply(q,o['ref'],members=members,fail_at='before_commit')
        self.assertFalse(before.exception.committed);self.assertIsNone(h.model._owner._set_revision)
        with self.assertRaises(v.f.SimulatedCrash) as after:h.model.apply(q,o['ref'],members=members,fail_at='after_commit')
        self.assertTrue(after.exception.committed)
        replay=h.model.apply(q,o['ref'],members=[])
        self.assertTrue(replay['historical_replay']);self.assertFalse(replay['fixture_current']);self.no_grants(replay)
        changed=copy.deepcopy(q);changed['request']['now']+=1
        with self.assertRaises(v.ERRORS):h.model.apply(changed,o['ref'],members=[])
        history=h.model.history();restored=v.Model(h.config,history)
        self.assertTrue(v.m.same(restored.snapshot(),h.model.snapshot()))
        tampered=copy.deepcopy(history);tampered[0]['reading']['payload']['status']='refuse'
        with self.assertRaises(v.ERRORS):v.Model(h.config,tampered)
        detached=h.model.history();detached.clear();self.assertTrue(h.model.history())

    def test_capacity_after_observation_closes_without_reopening_historical_set(self):
        h=self.h;q,o,r=h.enact();old_set=h.model._owner._set_revision
        q2=h.envelope('consume');members=h.bundles(q2)
        original=v.Model._room
        def no_action_room(model,event,closing=False):
            if event.get('kind')=='application' and event['envelope']['request']['action']=='consume':return False
            return original(model,event,closing)
        with patch.object(v.Model,'_room',no_action_room):
            observed=h.model.observe(q2,members=members)
            with self.assertRaises(v.ERRORS):h.model.apply(q2,observed['ref'],members=members)
        self.assertTrue(h.model._closed);self.assertEqual(h.model._owner._set_revision,old_set)
        history=h.model.history();self.assertEqual(history[-1]['kind'],'closed')
        restored=v.Model(h.config,history);self.assertTrue(restored._closed)
        with self.assertRaises(v.ERRORS):restored.observe(q2,members=members)
        replay=restored.apply(q,o['ref'],members=[])
        self.assertTrue(replay['historical_replay']);self.assertFalse(replay['fixture_current'])

if __name__=='__main__':unittest.main()
