"""Recomputed proofs cannot hide a changed native association or projection."""
import copy
import unittest
from unittest.mock import patch
import validate_recovery_bridge as v
from fixtures import ready, setup, envelope, reproof, ct, migrated, pt


class BindingBoundaries(unittest.TestCase):
    def rejected(self, callback):
        with self.assertRaises(v.Rejection): callback()

    def test_wrong_actor_and_purpose(self):
        pb,b,x,e=ready()
        for field,value in [('actor',ct.ext('actor','other')),('purpose','other')]:
            bad=copy.deepcopy(e);bad['request'][field]=value;bad=reproof(bad)
            self.rejected(lambda:v.recover(pb.m,bad,x['cut']))

    def test_forged_target_alias_and_native_relabel(self):
        pb,b,x,e=ready()
        for field,value in [('provider',ct.ext('binding','made-up')),('lease',ct.ext('lease','made-up')),
                            ('fencing',ct.ext('fencing','made-up'))]:
            bad=copy.deepcopy(e);bad['request'][field]=value;bad=reproof(bad)
            self.rejected(lambda:v.recover(pb.m,bad,x['cut']))

    def test_source_operation_resource_artifact_or_scope_substitution(self):
        pb,b,x,e=ready()
        for field,kind in [('resource','worker'),('artifact','artifact-revision')]:
            cfg=copy.deepcopy(pb.cfg);cfg[field]=ct.ext(kind,'other')
            source=migrated(cfg).m
            self.rejected(lambda:v.recover(source,e,x['cut']))
        cfg=copy.deepcopy(pb.cfg);cfg['dispatch']['operation']=ct.ext('capability-invocation','other')
        source=migrated(cfg).m;self.rejected(lambda:v.recover(source,e,x['cut']))
        cfg=copy.deepcopy(pb.cfg);cfg['dispatch']['actor']=pt.atest.actor('two');cfg['dispatch']['scope']=pt.atest.boundary('two')
        source=migrated(cfg).m;self.rejected(lambda:v.recover(source,e,x['cut']))
        other=copy.deepcopy(e)
        target=next(r for r in other['database']['records'] if r['ref']==other['request']['suspended'])
        target['payload']['lineage']['principal']='other'
        self.rejected(lambda:v.recover(pb.m,other,x['cut']))

    def test_checkpoint_payload_loss_or_changed_effect_is_rejected(self):
        pb,b,x,e=ready()
        for kind in ('checkpoint','effects','context'):
            bad=copy.deepcopy(e);bad['database']['records']=[r for r in bad['database']['records'] if r['ref']['kind']!=kind]
            self.rejected(lambda:v.recover(pb.m,bad,x['cut']))
        b.edit('effects','effects',lambda body:body.update(pending=[]))
        self.rejected(lambda:v.prepare(pb.m,b.database(),b.request))

    def test_managed_migration_row_or_binding_tamper(self):
        pb,b,x,e=ready();bad=copy.deepcopy(e)
        row=next(r for r in bad['database']['records'] if r['ref']['kind']=='migration')
        row['payload']['outcome']='unknown'
        self.rejected(lambda:v.recover(pb.m,bad,x['cut']))
        bad=copy.deepcopy(x['cut']);bad['native_digest']=ct.ext('test')['digest']
        self.rejected(lambda:v.recover(pb.m,e,bad))

    def test_missing_or_multiple_current_migration(self):
        pb,b,x,e=ready()
        for change in ('missing','duplicate'):
            bad=copy.deepcopy(e)
            if change=='missing':bad['database']['current'].remove(e['request']['migration'])
            else:bad['database']['current'].append(e['request']['migration'])
            self.rejected(lambda:v.recover(pb.m,bad,x['cut']))

    def test_stale_suspended_or_context_current_head(self):
        pb,b,x,e=ready()
        for ref in (e['request']['suspended'],e['request']['context']):
            bad=copy.deepcopy(e);bad['database']['current'].remove(ref)
            self.rejected(lambda:v.recover(pb.m,bad,x['cut']))

    def test_stale_proof_and_migration_self_dependency(self):
        pb,b,x,e=ready();bad=copy.deepcopy(e);bad['database']['current'].remove(bad['proofs'][-1])
        self.rejected(lambda:v.recover(pb.m,bad,x['cut']))
        bad=copy.deepcopy(e);bad['proofs'].append(bad['request']['migration'])
        self.rejected(lambda:v.recover(pb.m,bad,x['cut']))

    def test_extra_fields_and_size_boundary(self):
        pb,b,x,e=ready();bad=copy.deepcopy(e);bad['unowned']='value'
        self.rejected(lambda:v.recover(pb.m,bad,x['cut']))
        bad=copy.deepcopy(e);bad['request']['purpose']='x'*65537
        self.rejected(lambda:v.recover(pb.m,bad,x['cut']))

    def test_non_native_object_and_state_loss(self):
        pb,b,x,e=ready();self.rejected(lambda:v.recover(object(),e,x['cut']))
        del pb.m._records[v.c.key(pb.m._migration)]
        self.rejected(lambda:v.recover(pb.m,e,x['cut']))

    def test_full_plan_step_watermarks_commit_in_association(self):
        pb,b,x,e=ready()
        cp=next(r for r in b.records if r['ref']==b.request['checkpoint'])
        self.assertIsNone(cp['payload']['plan']);self.assertIsNone(cp['payload']['step'])
        # A different governed checkpoint cannot reuse the old migration association.
        b.edit('checkpoint','checkpoint',lambda body:body.update(plan=ct.ext('plan-watermark'),step=ct.ext('step-watermark')))
        self.rejected(lambda:v.prepare(pb.m,b.database(),b.request))

    def test_conflicting_or_multiply_current_assertion_is_not_ignored(self):
        pb,b,x,e=ready()
        for outcome in ('refuse','permit','unknown'):
            bad=copy.deepcopy(e)
            chosen=next(r for r in bad['database']['records'] if r['ref']==bad['proofs'][-1])
            payload=copy.deepcopy(chosen['payload']);payload['outcome']=outcome
            extra=v.c.record('predicate','other-current-authority',payload)
            bad['database']['records'].append(extra);bad['database']['current'].append(extra['ref'])
            self.rejected(lambda:v.recover(pb.m,bad,x['cut']))

    def test_cross_principal_containers_fail_even_with_fresh_native_migration_and_proofs(self):
        for kind,identity in (('context','context'),('cut','cut'),('workspace','workspace')):
            with self.subTest(kind=kind):
                pb,b=setup()
                b.edit(kind,identity,lambda body:body['lineage'].update(principal='ct62:other-principal'))
                cfg=copy.deepcopy(pb.cfg);db=v.c.Database(b.database(),v.c.Schemas())
                cfg['source_cut']=v.source_cut(db,b.request['context'])
                cfg['recovery_input']=v.recovery_input(cfg,db,b.request)
                source=migrated(cfg).m
                # The supplied rows/proofs are structurally valid and the richer
                # native association is exact; only this profile's scope rejects.
                source.recovery_input(source._migration)
                self.rejected(lambda:v.prepare(source,b.database(),b.request))
                # Construct the old profile's otherwise exact input, then restore
                # the guard before making assertions against the real bridge.
                strict=v.need
                def old_profile(condition,code):
                    if code!='bridge-source-lineage':strict(condition,code)
                with patch.object(v,'need',side_effect=old_profile):
                    old=v.prepare(source,b.database(),b.request)
                fresh=envelope(old['database'],old['request'])
                self.assertTrue(v.c.validate(fresh)['fixture_conformant'])
                self.rejected(lambda:v.recover(source,fresh,old['cut']))
