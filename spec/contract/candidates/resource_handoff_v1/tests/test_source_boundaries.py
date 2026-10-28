"""Producer correspondence cannot be substituted by valid caller labels."""
import copy
import unittest
from unittest.mock import patch
import validate_handoff as v
from fixtures import Builder,command

class SourceBoundaries(unittest.TestCase):
    def rejected(self,callback):
        with self.assertRaises(v.ERRORS):callback()
    def test_bounded_use_resource_subject_capability_profile_payload(self):
        f=Builder()
        for field in ('resource','subject','capability','profile'):
            resource=copy.deepcopy(f.resource);ref=resource['config'][field];resource['config'][field]=dict(ref,id='other')
            self.rejected(lambda:v.Model(resource,f.cfg))
        resource=copy.deepcopy(f.resource);resource['config']['payload_digest']=v.c.digest('other')
        self.rejected(lambda:v.Model(resource,f.cfg))
    def test_wrong_scope_actor_purpose_or_target_provider(self):
        f=Builder()
        for field in ('scope','actor','purpose'):
            cfg=copy.deepcopy(f.cfg)
            if field=='purpose':cfg['dispatch'][field]='other'
            else:cfg['dispatch'][field]=copy.deepcopy(cfg['dispatch'][field]);cfg['dispatch'][field]['tenant'][-1]='other'
            self.rejected(lambda:v.Model(f.resource,cfg))
        cfg=copy.deepcopy(f.cfg);cfg['target_configuration']=dict(cfg['target_configuration'],id='other')
        self.rejected(lambda:v.Model(f.resource,cfg))
    def test_forged_lease_guard_is_rejected_before_native_consumer(self):
        f=Builder();e=f.event('begin_migration',{})
        row=copy.deepcopy(e['envelope']['guards'][-1]);row['payload']['allowed']=False
        forged=v.c.record('convergence-guard',row['ref']['id'],row['payload'],row['ref']['revision'])
        e['envelope']['guards'][-1]=forged;e['envelope']['payload_digest']=v.p.payload_digest(f.m._provider.config_digest,e['envelope']['request'],e['envelope']['guards'])
        self.rejected(lambda:f.m.apply(e));self.assertIsNone(f.m._provider._migration_attempt)
    def test_forged_handoff_same_payload_different_source_identity(self):
        f=Builder();f.begin();f.move_target();f.observe();row=f.m.handoff()
        forged=v.c.record('resource-handoff','foreign-issuer-label',row['payload'])
        e=f.event('reconcile_migration',dict(outcome='succeeded',observations=f.m._provider._migration_observations[:],handoff=forged))
        plain=v.p.Model(f.cfg,f.m._provider.history());plain.apply(e['envelope'])
        self.assertEqual(plain.resolve(plain._migration)['outcome'],'succeeded')
        self.rejected(lambda:f.m.apply(e));self.assertEqual(f.m._provider.resolve(f.m._provider._migration)['outcome'],'unknown')
    def test_wrong_initial_source_fence_and_future_target_lease(self):
        f=Builder()
        cfg=copy.deepcopy(f.cfg);cfg['source_fence']['token']='other';self.rejected(lambda:v.Model(f.resource,cfg))
        cfg=copy.deepcopy(f.cfg);cfg['target_fence']['lease']=dict(cfg['target_fence']['lease'],id='other');m=v.Model(f.resource,cfg)
        f.m=m;f.begin();m.apply(f.resource_event(f.move));self.rejected(lambda:m.handoff())
    def test_invalid_binding_fields_and_missing_cut(self):
        f=Builder()
        for change in ('extra','missing','profile'):
            e=copy.deepcopy(f.move)
            if change=='extra':e['request']['binding']['unknown']=True
            elif change=='missing':e['request'].pop('binding')
            else:e['request']['binding']['profile']=v.c.digest('other')
            self.rejected(lambda:f.m.apply(f.resource_event(e)))
    def test_inherited_dispatch_cannot_bypass_selected_binding(self):
        f=Builder();f.begin();f.move_target()
        self.rejected(lambda:f.m._resource._native.dispatch(None,None,None))
        self.rejected(lambda:f.m._resource._native.dispatch_guard(None,None,None,None))
    def test_corrupt_or_lost_atomic_native_and_composition_members(self):
        for field in ('_lease','_publication','_head'):
            f=Builder().ready();setattr(f.m._resource._native,field,None);self.rejected(lambda:f.m.recovery_input())
        f=Builder().ready();f.m._events.pop();self.rejected(lambda:f.m.recovery_input())
        f=Builder().ready();f.m._provider._migration_observations.clear();self.rejected(lambda:f.m.recovery_input())
    def test_response_replay_cannot_override_new_negative_resource_cut(self):
        f=Builder().ready();old=f.m.history()[-1];f.resource_apply('revoke');self.rejected(lambda:f.m.apply(old))
    def test_detached_result_and_unknown_fields_size(self):
        f=Builder().ready();result=f.m.recovery_input();result['resource_source']['selection']['provider']['id']='other'
        self.assertNotEqual(result['resource_source'],f.m.recovery_input()['resource_source'])
        bad=dict(kind='provider',envelope={},extra=True);self.rejected(lambda:f.m.apply(bad))
        bad=copy.deepcopy(f.move);bad['request']['reason']='x'*65537;self.rejected(lambda:f.m.apply(f.resource_event(bad)))

    def test_malformed_resource_shape_rejects_before_binding_lookup(self):
        f=Builder();e=copy.deepcopy(f.move);e['request'].pop('operation')
        self.rejected(lambda:f.m.apply(f.resource_event(e)))
    def test_read_window_resource_change_cannot_return_cached_success(self):
        f=Builder().ready();original=v.p.Model.route
        def change(owner,presented):
            result=original(owner,presented)
            if owner is f.m._provider:f.resource_apply('revoke')
            return result
        with patch.object(v.p.Model,'route',new=change):
            self.rejected(lambda:f.m.route(f.cfg['target_fence']))
