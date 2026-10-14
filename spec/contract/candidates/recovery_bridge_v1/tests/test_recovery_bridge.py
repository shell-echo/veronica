"""Core current-cut consumption, all observations remain non-granting."""
import copy
import unittest
from unittest.mock import patch
import validate_recovery_bridge as v
from fixtures import ready, setup, envelope, reproof, ct, migrated


class RecoveryBridge(unittest.TestCase):
    def rejected(self, callback):
        with self.assertRaises(v.Rejection): callback()

    def test_actual_success_preserves_pending_effects_and_owner_state(self):
        pb, b, prepared, e = ready(); before = pb.m.snapshot()
        result = v.recover(pb.m, e, prepared['cut'])
        self.assertTrue(result['fixture_conformant']); self.assertTrue(result['fixture_recovery_conformant'])
        self.assertEqual(result['pending_effects'], [ct.ext('effect','possibly-dispatched')])
        for key in ('continuation_applied','resend_authorized','usage_inferred','terminal_inferred','execution_state_changed'):
            self.assertFalse(result[key])
        for key in v.p.NO_GRANTS: self.assertFalse(result[key])
        self.assertEqual(pb.m.snapshot(), before)
        self.assertEqual(result['binding']['native']['handoff']['payload']['issuer'],'BP04-ResourceLifecycle')

    def test_unknown_has_no_recovery_input(self):
        pb,b = setup('unknown'); self.rejected(lambda:v.prepare(pb.m,b.database(),b.request))

    def test_failed_has_no_recovery_input(self):
        pb,b = setup('failed'); self.rejected(lambda:v.prepare(pb.m,b.database(),b.request))

    def test_only_target_route_is_current(self):
        pb,b,x,e = ready(); pb.m.route(pb.cfg['target_fence'])
        self.rejected(lambda:pb.m.route(pb.cfg['source_fence']))
        self.assertFalse(v.recover(pb.m,e,x['cut'])['bp01_recovery'])

    def test_late_observation_invalidates_old_success(self):
        pb,b,x,e = ready(); pb.apply('observe_migration',dict(row=pb.migration_observation('failed')),fence=pb.cfg['target_fence'])
        self.rejected(lambda:v.recover(pb.m,e,x['cut']))
        self.rejected(lambda:pb.m.route(pb.cfg['target_fence']))
        self.assertEqual(pb.m.resolve(x['binding']['native']['decision']['ref'])['outcome'],'succeeded')

    def test_new_reconciliation_needs_new_projection_and_proofs(self):
        pb,b,x,e = ready(); pb.apply('observe_migration',dict(row=pb.migration_observation('failed')),fence=pb.cfg['target_fence']); pb.reconcile('succeeded')
        newer=v.prepare(pb.m,b.database(),b.request)
        self.assertNotEqual(newer['request']['migration'],x['request']['migration'])
        self.rejected(lambda:v.recover(pb.m,e,x['cut']))
        fresh=envelope(newer['database'],newer['request'])
        self.assertTrue(v.recover(pb.m,fresh,newer['cut'])['fixture_recovery_conformant'])
        self.rejected(lambda:v.recover(pb.m,fresh,x['cut']))

    def test_negative_native_guards_invalidate_read(self):
        for role in v.p.ROLES:
            with self.subTest(role=role):
                pb,b,x,e=ready();pb.apply('observe_migration',dict(row=copy.deepcopy(pb.m._records[v.c.key(pb.m._migration_observations[-1])])),
                                         allowed={role:False},fence=pb.cfg['target_fence'])
                self.rejected(lambda:v.recover(pb.m,e,x['cut']))

    def test_backpressure_invalidates_read(self):
        pb,b,x,e=ready();pb.apply('observe_migration',dict(row=copy.deepcopy(pb.m._records[v.c.key(pb.m._migration_observations[-1])])),
                                  backpressure=True,fence=pb.cfg['target_fence'])
        self.rejected(lambda:v.recover(pb.m,e,x['cut']))

    def test_exact_native_retry_does_not_grant_or_duplicate(self):
        pb,b,x,e=ready();before=pb.m.history();result=pb.m.apply(before[-1])
        self.assertFalse(result['bp01_recovery']);self.assertEqual(before,pb.m.history())
        self.assertTrue(v.recover(pb.m,e,x['cut'])['fixture_recovery_conformant'])

    def test_detached_output_cannot_mutate_source(self):
        pb,b,x,e=ready();result=v.recover(pb.m,e,x['cut']);result['binding']['native']['config']['purpose']='other'
        result['pending_effects'].clear();self.assertTrue(v.recover(pb.m,e,x['cut'])['pending_effects'])

    def test_cut_and_aliases_are_not_native_refs(self):
        pb,b,x,e=ready();mapped=x['binding']['mappings']
        self.assertNotEqual(mapped['source_provider']['id'],pb.cfg['dispatch']['provider']['id'])
        self.assertNotEqual(mapped['target_fence']['lease']['digest'],pb.cfg['target_fence']['lease']['digest'])
        self.assertNotEqual(mapped['target_fence']['lease'],mapped['target_fence']['fencing'])
        self.assertEqual(v.bindings(pb.cfg),mapped)
        self.assertEqual(x['binding']['native']['config']['resource'],pb.cfg['resource'])
        self.assertEqual(x['binding']['native']['config']['artifact'],pb.cfg['artifact'])

    def test_all_current_ct07_predicates_are_required(self):
        pb,b,x,e=ready()
        for role,_ in v.c.roles(e['request']):
            with self.subTest(role=role):
                denied=ct.poison_proof(e,role,lambda body:body.update(outcome='refuse'))
                self.rejected(lambda:v.recover(pb.m,denied,x['cut']))

    def test_native_restoration_and_corruption(self):
        pb,b,x,e=ready();restored=v.p.Model(pb.cfg,pb.m.history())
        self.assertTrue(v.recover(restored,e,x['cut'])['fixture_recovery_conformant'])
        restored._migration_observations.clear();self.rejected(lambda:v.recover(restored,e,x['cut']))

    def test_profile_refuses_non_migration(self):
        pb,b,x,e=ready();q=copy.deepcopy(b.request);q['migration_required']=False
        self.rejected(lambda:v.prepare(pb.m,b.database(),q))

    def test_stale_native_fence_rejects_without_clearing_success(self):
        pb,b,x,e=ready();before=pb.m.history()
        self.rejected(lambda:pb.apply('observe_migration',dict(row=pb.migration_observation('failed')),
                                      fence=pb.cfg['source_fence']))
        self.assertEqual(before,pb.m.history())
        self.assertTrue(v.recover(pb.m,e,x['cut'])['fixture_recovery_conformant'])

    def test_positive_guard_refresh_needs_new_cut_with_same_observations(self):
        pb,b,x,e=ready();observations=pb.m._migration_observations[:]
        row=copy.deepcopy(pb.m._records[v.c.key(observations[-1])])
        pb.apply('observe_migration',dict(row=row),fence=pb.cfg['target_fence'])
        self.assertEqual(observations,pb.m._migration_observations)
        self.rejected(lambda:v.recover(pb.m,e,x['cut']))
        new=v.prepare(pb.m,b.database(),b.request)
        self.assertNotEqual(new['cut']['native_digest'],x['cut']['native_digest'])
        self.assertTrue(v.recover(pb.m,envelope(new['database'],new['request']),new['cut'])['fixture_recovery_conformant'])

    def test_full_optional_watermarks_can_be_consumed(self):
        pb,b=setup()
        b.edit('checkpoint','checkpoint',lambda body:body.update(plan=ct.ext('plan-watermark'),step=ct.ext('step-watermark')))
        cfg=copy.deepcopy(pb.cfg);db=v.c.Database(b.database(),v.c.Schemas())
        cfg['recovery_input']=v.recovery_input(cfg,db,b.request)
        source=migrated(cfg).m;new=v.prepare(source,b.database(),b.request)
        result=v.recover(source,envelope(new['database'],new['request']),new['cut'])
        self.assertEqual(result['binding']['association'],cfg['recovery_input'])
        cp=db.resolve(b.request['checkpoint']);self.assertIsNotNone(cp['plan']);self.assertIsNotNone(cp['step'])
        self.assertEqual(result['pending_effects'],[ct.ext('effect','possibly-dispatched')])

    def test_source_change_at_either_read_window_fails_closed(self):
        for window in ('after_prepare','during_validate'):
            with self.subTest(window=window):
                pb,b,x,e=ready()
                def refresh():
                    row=copy.deepcopy(pb.m._records[v.c.key(pb.m._migration_observations[-1])])
                    pb.apply('observe_migration',dict(row=row),fence=pb.cfg['target_fence'])
                if window=='after_prepare':
                    original=v.native_cut;calls=[0]
                    def hook(owner):
                        result=original(owner);calls[0]+=1
                        if calls[0]==1:refresh()
                        return result
                    with patch.object(v,'native_cut',side_effect=hook):
                        self.rejected(lambda:v.recover(pb.m,e,x['cut']))
                else:
                    original=v.c.validate
                    def hook(envelope):
                        result=original(envelope);refresh();return result
                    with patch.object(v.c,'validate',side_effect=hook):
                        self.rejected(lambda:v.recover(pb.m,e,x['cut']))
