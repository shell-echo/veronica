"""Current-source, identity, transaction and corruption failure boundaries."""
import copy
import unittest
from unittest.mock import patch
import validate_continuation as v
from fixtures import Builder,ef,gt

class Boundaries(unittest.TestCase):
    def no_claim(self,f,event):
        before=f.m._execution._machine.snapshot()
        try:result=f.m.apply(event)
        except v.ERRORS:result=None
        if result is not None:self.assertEqual(result['path'],'B',result)
        self.assertEqual(before,f.m._execution._machine.snapshot());return result
    def test_denied_resume_identity_cannot_be_reused_by_another_execution_operation(self):
        f=Builder().ready();event=f.event();event['cut']['resource_digest']=v.c.digest('stale')
        self.assertEqual(f.m.apply(event)['path'],'B')
        identity=event['transition']['execution']['request']['idempotency']
        q=ef.normalize(ef.x.request(f.m._execution._machine,'run.request-stop',identity=identity,data=dict(reason='failure',mode='protective')))
        envelope=ef.x.oracle(q)
        for i,row in enumerate(envelope['proofs']):row['ref']['id']='independent-stop-proof-'+str(i)
        envelope['decision']['inputs']=[row['ref'] for row in envelope['proofs']]
        envelope['decision']['ref']['id']='independent-stop-decision';ef.x.seal_decision(envelope)
        inner=dict(kind='transition',execution=envelope,database=None,decision=None,command=None,now=f.a.b.now)
        before=f.m._execution._machine.snapshot()
        with self.assertRaises(v.ERRORS):f.m.apply(dict(kind='execution',event=inner))
        self.assertEqual(before,f.m._execution._machine.snapshot())
        receipt=f.m.apply(dict(kind='execution',event=event['transition']))
        self.assertEqual(receipt['path'],'B');self.assertTrue(receipt['historical_replay'])
        self.assertFalse(receipt['fixture_execution_applied']);self.assertFalse(receipt['continuation_claimed'])
        self.assertEqual(before,f.m._execution._machine.snapshot())
    def test_audit_identity_is_shared_by_wrapper_and_ordinary_execution_routes(self):
        f=Builder().ready();event=f.event();event['cut']['resource_digest']=v.c.digest('stale')
        self.assertEqual(f.m.apply(event)['path'],'B')
        first=event['transition']['execution']['request']['idempotency']
        other=copy.deepcopy(event);q=other['transition']['execution']['request'];q['idempotency']='another-denial'
        other['transition']['execution']=ef.x.oracle(q);self.assertEqual(f.m.apply(other)['path'],'B')
        audit=dict(kind='audit',id='shared-audit',application=first)
        wrapped=dict(kind='execution',event=audit)
        for initial,retry in ((audit,wrapped),(wrapped,audit)):
            trial=copy.deepcopy(f);before=trial.m._execution._machine.snapshot();trial.m.apply(initial)
            snapshot=trial.m.snapshot();self.assertTrue(trial.m.apply(retry)['historical_replay']);self.assertEqual(snapshot,trial.m.snapshot())
            conflict=copy.deepcopy(retry)
            (conflict['event'] if conflict['kind']=='execution' else conflict)['application']='another-denial'
            with self.assertRaises(v.ERRORS):trial.m.apply(conflict)
            self.assertEqual(snapshot,trial.m.snapshot());self.assertEqual(before,trial.m._execution._machine.snapshot())
    def test_native_cut_cannot_be_replaced_by_same_source_labels(self):
        f=Builder();inputs=copy.deepcopy(f.inputs)
        inputs['source']['provider_checkpoint']=gt.ct.ext('provider-observation','other')
        with self.assertRaises(v.ERRORS):v.Model(**inputs)
    def test_native_checkpoint_or_old_fence_mismatch_rejects_projection(self):
        f=Builder();owner=copy.deepcopy(f.m._execution)
        owner._machine._state['runs']['root']['fencing']=ef.x.entity('fencing','foreign')
        with self.assertRaises(v.ERRORS):v.project(owner,f.resource,f.cfg,f.source,'root')
    def test_independent_execution_projection_cannot_replace_native_producer(self):
        f=Builder().ready();event=f.event();db=event['recovery']['database']
        row=next(r for r in db['records'] if r['ref']['kind']=='execution');row['payload']['ownership']='99'
        changed=v.c.record('execution',row['ref']['id'],row['payload'],row['ref']['revision']);row.update(changed)
        self.no_claim(f,event)
    def test_stale_cut_wrong_lease_fence_checkpoint_or_migration_does_not_claim(self):
        f=Builder().ready();original=f.event()
        for field,value in [('checkpoint',ef.x.entity('checkpoint','other')),('fencing',ef.x.entity('fencing','other')),
                            ('cuts',[ef.x.entity('cut','other')]),('migration','unknown')]:
            trial=copy.deepcopy(f);event=copy.deepcopy(original);event['transition']['execution']['request']['data'][field]=value
            ef.x.seal_decision(event['transition']['execution']);self.no_claim(trial,event)
    def test_wrong_actor_lineage_or_target_cannot_use_recovery(self):
        f=Builder().ready();original=f.event()
        for field,value in [('actor','other'),('lineage',['a','b','c','d']),('run','other'),('workorder','other')]:
            trial=copy.deepcopy(f);event=copy.deepcopy(original);event['transition']['execution']['request'][field]=value
            ef.x.seal_decision(event['transition']['execution']);self.no_claim(trial,event)
    def test_invalid_decision_rejects_before_denial_cache_or_claim(self):
        f=Builder().ready();event=f.event();event['transition']['execution']['decision']['ref']['digest']=v.c.digest('bad')
        with self.assertRaises(v.ERRORS):f.m.apply(event)
        self.assertEqual(f.m._resumes,{});self.assertEqual(f.m._execution._machine.snapshot()['checkpoint_uses'],{})
    def test_changed_payload_under_committed_identity_conflicts(self):
        f=Builder().ready();event=f.event();self.assertEqual(f.m.apply(event)['path'],'A');before=f.m.snapshot()
        event['transition']['execution']['request']['data']['migration']='unknown'
        with self.assertRaises(v.ERRORS):f.m.apply(event)
        self.assertEqual(before,f.m.snapshot())
    def test_late_migration_observation_or_new_target_lease_closes_old_cut(self):
        f=Builder().ready();event=f.event();f.gh.m=f.m._handoff
        observation=f.gh.event('observe_migration',dict(row=f.gh.observation('failed')))
        f.m.apply(dict(kind='handoff',event=observation));self.no_claim(f,event)
        f=Builder().ready();event=f.event();f.resource_change('renew');self.no_claim(f,event)
    def test_negative_current_predicate_is_remembered_after_omission(self):
        f=Builder().ready();original=f.event();event=copy.deepcopy(original)
        event['recovery']=gt.ct.poison_proof(event['recovery'],'privacy',lambda p:p.update(outcome='unknown'))
        self.no_claim(f,event);self.assertTrue(f.m.snapshot()['recovery_failed'])
        other=copy.deepcopy(original);other['transition']['execution']['request']['idempotency']='after-negative'
        ef.x.seal_decision(other['transition']['execution']);self.no_claim(f,other)
    def test_corrupt_native_claim_publication_or_journal_cannot_restore(self):
        f=Builder().ready()
        for field in ('checkpoints','publications','current'):
            trial=copy.deepcopy(f);trial.m._execution._machine._state[field].clear()
            with self.assertRaises(v.ERRORS):trial.m.snapshot()
        trial=copy.deepcopy(f);trial.m._events.pop()
        with self.assertRaises(v.ERRORS):trial.m.snapshot()
    def test_outer_resource_change_during_resume_is_retained_without_bp01_claim(self):
        f=Builder().ready();event=f.event();before=f.m._execution._machine.snapshot();original=v.n.Model.apply;fired=[]
        def race(owner,inner):
            result=original(owner,inner)
            if inner.get('kind')=='transition' and inner['execution']['request']['operation']=='run.resume' and not fired:
                fired.append(True);f.resource_change()
            return result
        with patch.object(v.n.Model,'apply',new=race):
            with self.assertRaises(v.ERRORS):f.m.apply(event)
        self.assertTrue(fired);self.assertEqual(before,f.m._execution._machine.snapshot())
        self.assertEqual(f.m._handoff._resource.material()['decision']['payload']['state'],'revoked')
    def test_unknown_fields_oversized_cut_and_forgotten_source_are_rejected(self):
        f=Builder().ready();event=f.event();event['cut']['unknown']='x'*65537
        with self.assertRaises(v.ERRORS):f.m.apply(event)
        with self.assertRaises(v.ERRORS):f.m.apply(dict(kind='source',database=dict(records=[],current=[])))
        with self.assertRaises(v.ERRORS):f.m.apply(dict(kind='audit',id='none',application='none',extra=True))
