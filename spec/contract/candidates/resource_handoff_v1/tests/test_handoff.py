"""Actual same-slot CT33 binding successor to actual CT34 migration."""
import copy
import unittest
import validate_handoff as v
from fixtures import Builder,command,recovery_database,recovery_envelope

class HandoffTests(unittest.TestCase):
    def rejected(self,callback):
        with self.assertRaises(v.ERRORS):callback()
    def test_actual_single_slot_handoff_and_routes(self):
        f=Builder().ready();source=f.m._resource._source;target=f.m._resource.proof()
        self.assertEqual(v.c.slot(source['decision']),v.c.slot(target['decision']))
        self.assertGreater(target['generation'],source['generation']);self.assertNotEqual(target['token'],source['token'])
        self.rejected(lambda:f.m._resource.check_use(source));f.m._resource.check_use(target)
        lease=f.m._resource.resolve(target['lease']);self.assertEqual(lease['provider'],f.cfg['target_provider'])
        self.assertEqual(lease['binding_cut']['profile'],f.m._resource.profile_digest)
        self.assertTrue(f.m.route(f.cfg['target_fence'])['route_predicate_conformant'])
        self.rejected(lambda:f.m.route(f.cfg['source_fence']))
        result=f.m.recovery_input();self.assertTrue(result['recovery_input_candidate'])
        for key in v.NO_GRANTS:self.assertFalse(result[key])
    def test_predicted_target_is_not_actual_lease(self):
        f=Builder();f.begin();self.rejected(lambda:f.m.handoff());self.rejected(lambda:f.m.route(f.cfg['target_fence']))
        f.observe();self.rejected(lambda:f.reconcile())
    def test_failed_and_unknown_migration_grant_neither_route(self):
        for outcome in ('unknown','failed'):
            f=Builder();f.begin()
            if outcome=='failed':f.move_target();f.observe(outcome);f.reconcile(outcome)
            self.rejected(lambda:f.m.route(f.cfg['source_fence']));self.rejected(lambda:f.m.route(f.cfg['target_fence']))
            self.rejected(lambda:f.m.recovery_input())
    def test_move_authorization_binds_entire_binding_cut(self):
        f=Builder();f.begin();bad=copy.deepcopy(f.move);bad['request']['binding']['configuration']=v.c.record('configuration','other',{})['ref']
        self.rejected(lambda:f.m.apply(f.resource_event(bad)))
        denied=command(f.m._resource,target=True,allowed=False)
        self.rejected(lambda:f.m.apply(f.resource_event(denied)))
    def test_unique_cas_and_no_return_to_source(self):
        f=Builder();f.begin();before=f.m.snapshot();f.move_target()
        competing=copy.deepcopy(f.move);competing['request']['idempotency']='competitor'
        self.rejected(lambda:f.m.apply(f.resource_event(competing)))
        back=command(f.m._resource);back['request']['binding'].update({k:f.resource['config'][k] for k in ('provider','configuration')})
        self.rejected(lambda:f.m.apply(f.resource_event(back)))
        self.assertNotEqual(before['resource']['native']['_head'],f.m._resource._native._head)
    def test_retirement_survives_consumer_failure(self):
        f=Builder();f.begin();f.move_target();before=f.m._resource.snapshot()
        event=f.event('observe_migration',dict(row=f.observation()))
        event['envelope']['guards'][-1]['payload']['token']='forged'
        self.rejected(lambda:f.m.apply(event));self.assertEqual(before,f.m._resource.snapshot())
        self.rejected(lambda:f.m._resource.check_use(f.m._resource._source))
    def test_resource_revocation_invalidates_cached_success_and_retains_late_evidence(self):
        f=Builder().ready();f.resource_apply('revoke')
        self.rejected(lambda:f.m.recovery_input());self.rejected(lambda:f.m.route(f.cfg['target_fence']))
        f.observe('failed');self.assertEqual(len(f.m._provider._migration_observations),2)
    def test_target_renewal_is_not_old_success(self):
        f=Builder().ready();f.resource_apply('renew')
        self.rejected(lambda:f.m.recovery_input());self.rejected(lambda:f.m.route(f.cfg['target_fence']))
    def test_time_observations_do_not_change_authority(self):
        f=Builder().ready();before=f.m._resource.proof();handoff=f.m.handoff();f.time()
        self.assertEqual(before,f.m._resource.proof());self.assertEqual(handoff,f.m.handoff())
        self.assertTrue(f.m.recovery_input()['recovery_input_candidate'])
    def test_cleanup_unknown_or_failed_does_not_prove_target_use(self):
        for outcome in ('unknown','failed'):
            f=Builder().ready();f.resource_apply('drain');f.resource_apply('cleanup');f.effect(outcome)
            self.rejected(lambda:f.m.recovery_input());self.rejected(lambda:f.m._resource.check_use(f.m._resource.proof()))
    def test_original_prefix_and_native_lease_bytes_preserved(self):
        f=Builder();base=v.r.Model(f.resource['config'],f.resource['bootstrap']);before=base.snapshot()
        state=f.m._resource.snapshot()['native']
        for key,row in before['_records'].items():self.assertEqual(state['_records'][key],row)
        self.assertEqual(base.proof(),f.m._resource._source)
        f.begin();f.move_target();self.assertEqual(len([e for e in f.m._resource._native._history if e['request']['operation']=='plan']),1)
    def test_exact_replay_restore_and_no_duplicate_history(self):
        f=Builder().ready();event=f.m.history()[-1];before=f.m.snapshot();result=f.m.apply(event)
        self.assertFalse(result['fixture_provider_applied']);self.assertEqual(before,f.m.snapshot())
        restored=v.Model(f.resource,f.cfg,f.m.history());self.assertEqual(restored.snapshot(),f.m.snapshot())
        self.rejected(lambda:v.Model(f.resource,f.cfg,f.m.history()+[event]))
    def test_before_and_after_commit_resource_and_provider_windows(self):
        for kind in ('resource','provider'):
            f=Builder()
            if kind=='resource':f.begin()
            event=f.resource_event(f.move) if kind=='resource' else f.event('begin_migration',{})
            before=f.m.snapshot()
            with self.assertRaises(v.r.SimulatedCrash) as error:f.m.apply(event,fail_at='before_commit')
            self.assertFalse(error.exception.committed);self.assertEqual(before,f.m.snapshot())
            with self.assertRaises(v.r.SimulatedCrash) as error:f.m.apply(event,fail_at='after_commit')
            self.assertTrue(error.exception.committed);self.assertNotEqual(before,f.m.snapshot())
            result=f.m.apply(event);self.assertFalse(result['fixture_resource_applied']);self.assertFalse(result['fixture_provider_applied'])
    def test_actual_ct62_ct07_recovery_consumer_and_pending_effects(self):
        f=Builder();db=recovery_database(f.cfg);f.m=v.Model(f.resource,f.cfg);f.ready()
        prepared=f.m.prepare_recovery(db.database(),db.request);e=recovery_envelope(prepared)
        result=f.m.recover(e,prepared['cut']);self.assertTrue(result['fixture_recovery_conformant'])
        self.assertEqual(len(result['pending_effects']),1);self.assertFalse(result['execution_state_changed'])
        f.resource_apply('revoke');self.rejected(lambda:f.m.recover(e,prepared['cut']))

    def test_native_cleanup_resolution_then_recovery_handoff(self):
        f=Builder();events=[]
        # Derive an exact future fence with the actual native transition engine.
        shadow=copy.deepcopy(f);shadow.begin()
        shadow.resource_apply('drain');shadow.resource_apply('cleanup');shadow.effect('succeeded')
        n=shadow.m._resource._native
        evidence=v.c.record('protected-resource-resolution','ct63-resolution',dict(issuer=v.r.OWNER,config=n.config_digest,
            decision=n._head,attempt=n._attempt,observations=n._effect_cut(),outcome='succeeded'))
        shadow.resource_apply('reconcile',evidence=evidence,outcome='succeeded')
        shadow.resource_apply('recover',target=True,holder=f.resource['config']['holders'][1])
        events=[e for e in shadow.m.history() if e['kind']=='resource']
        f.cfg['target_fence']=v.fence(shadow.m._resource.proof());f.m=v.Model(f.resource,f.cfg)
        f.begin()
        for event in events:
            f.m.apply(event)
            if event['envelope']['request']['operation']=='cleanup':
                self.rejected(lambda:f.m.handoff())
                self.rejected(lambda:f.m._resource.check_use(f.m._resource.proof()))
        f.observe();f.reconcile();self.assertTrue(f.m.route(f.cfg['target_fence'])['route_predicate_conformant'])
        self.assertFalse(f.m.recovery_input()['physical_absence'])

    def test_historical_source_receipts_replay_after_target_switch_without_authority(self):
        f=Builder();f.time();old=f.m.history()[-1]
        saved=copy.deepcopy(f.m._resource._native._replays[old['envelope']['request']['idempotency']]['result'])
        f.move=command(f.m._resource,target=True,holder=f.resource['config']['holders'][1])
        f.cfg['target_fence']=v.fence(f.m._resource.preview(f.move))
        f.m=v.Model(f.resource,f.cfg,f.m.history());f.begin();f.move_target()
        before=f.m.snapshot();result=f.m.apply(old)
        self.assertEqual(result['current'],saved['current']);self.assertEqual(result['lease'],saved['lease'])
        self.assertFalse(result['fixture_resource_applied']);self.assertFalse(result['fixture_provider_applied'])
        # The immutable imported prefix is also already a saved native command.
        f.m.apply(f.resource_event(f.resource['bootstrap'][-1]))
        self.assertEqual(before,f.m.snapshot());self.rejected(lambda:f.m._resource.check_use(f.m._resource._source))
        changed=copy.deepcopy(old);e=changed['envelope'];e['request']['reason']='different retry'
        e['payload_digest']=v.r.payload_digest(f.m._resource._native.config_digest,e['request'],e['authorization'])
        self.rejected(lambda:f.m.apply(changed));self.assertEqual(before,f.m.snapshot())

    def test_target_switch_requires_committed_migration_and_preserves_source_on_rejection(self):
        f=Builder();before=f.m.snapshot()
        self.rejected(lambda:f.move_target());self.assertEqual(before,f.m.snapshot())
        f.m._resource.check_use(f.m._resource._source)
        f.begin();f.move_target();f.observe();f.reconcile()
        self.assertTrue(f.m.route(f.cfg['target_fence'])['route_predicate_conformant'])
        self.rejected(lambda:f.m._resource.check_use(f.m._resource._source))
