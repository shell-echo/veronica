"""Replay real CT06 transitions, then test exact CT07 source and recovery inputs."""
import copy
import unittest
import compose_f01 as f
import validate_conversation as v
from test_conversation_contract import fixture, supplied_memory, fresh_proofs, OLD, L, ext, SCHEMAS
c=v.c
E=v.launcher.load_checked('_ct08_execution_fixtures',v.ROOT.parent/'execution_v1/tests/test_execution_contract.py',
    'f190730cf70d0d18d0742d3d2800c4223b808dd5a18f4342f5520cc9fd204e4d')


def trace_fixture():
    b=OLD.recovery_fixture();b.records=[r for r in b.records if r['ref']['kind'] not in ('execution','checkpoint')]
    b.current=[r for r in b.current if r['kind'] not in ('execution','checkpoint')]
    bundle=b.add('source-bundle','bundle',{'lineage':L.copy(),'context':b.ref('context','context'),
        'history':b.ref('cut','cut'),'workspace':b.ref('workspace','workspace'),'effects':b.ref('effects','effects'),
        'provider':ext('binding','old'),'provider_checkpoint':ext('provider-observation'),'plan':None,'step':None,
        'leases':[{'fencing':ext('fencing','old'),'lease':ext('lease','old')},{'fencing':ext('fencing','new'),'lease':ext('lease','new')}]})
    cut=f.bundle_cut(bundle);trace=[];machine=f.ex.Machine()
    for i,op in enumerate(['wo.create','run.activate','run.request-suspend','run.confirm-suspend']):
        data={'cuts':[cut]} if op in ('wo.create','run.confirm-suspend') else {'fencing':ext('fencing','old')} if op=='run.activate' else None
        req=E.request(machine,op,data=data,identity='trace-'+str(i));req['lineage']=list(L.values())
        envelope=E.oracle(req);assert machine.apply(envelope)['path']=='A';trace.append(envelope)
    return b,trace,machine


def recovery_fixture():
    b,trace,machine=trace_fixture();projected=f.replay(trace,b.database())
    native=OLD.Builder();native.records=copy.deepcopy([r for r in b.records if r['ref']['kind']!='source-bundle'])+projected['records']
    native.current=[r for r in b.current if r['kind']!='source-bundle']+projected['current']
    native.request=copy.deepcopy(b.request)
    native.request.update(checkpoint=list(projected['checkpoint_map'].values())[0],suspended=projected['current'][0])
    return b,trace,machine,native,projected


def consume_projection(b,projection):
    native=OLD.Builder();native.records=[r for r in b.records if r['ref']['kind'] in c.NATIVE]+projection['records']
    native.current=[r for r in b.current if r['kind'] in c.NATIVE]+[r['ref'] for r in projection['records']]
    policy=native.add('precedence','precedence',{'roles':['instruction','data'],'modes':['model_consume'],'max_depth':'8'})
    target=native.add('target','target',{'offering':ext('offering'),'binding':ext('binding'),'representation':ext('representation'),'mode':'model_consume','unit':'fixture-token','limit':'100'})
    sources=projection['records'][-1]['payload']['sources']
    context=native.add('context','projected-context',{'lineage':L.copy(),'actor':ext('actor'),'purpose':'consume projected conversation',
        'attempt':ext('attempt'),'cut':projection['cut'],'precedence':policy,'target':target,
        'entries':[{'source':r,'selected':['u1','u2'],'omitted':[],'measured':'2','allocated':'2'} for r in sources],'unit':'fixture-token'})
    native.request={'operation':'consume','subject':context};return native


class CompositionTests(unittest.TestCase):
    def test_history_projection_real_context_consume(self):
        b=fixture();projection=f.project_sources(b.database(),b.ref('history','history'));native=consume_projection(b,projection)
        self.assertTrue(c.validate(native.envelope())['fixture_conformant']);self.assertFalse(projection['operation_authorized'])
        p=projection['records'][0]['payload'];source=next(r['payload'] for r in b.records if r['ref']['kind']=='source')
        for field in ['units','author','owner','creator','role','representation','trust']:self.assertEqual(p[field],source[field])
        self.assertIn(f.provenance(b.ref('history','history')),p['provenance']);self.assertEqual(p['derivation']['sources'],[b.ref('source','text')])
    def test_current_native_read_and_context_both_required(self):
        b=fixture();p=f.project_sources(b.database(),b.ref('history','history'));native=consume_projection(b,p)
        model=v.Model(b.database(),SCHEMAS)
        self.assertTrue(f.check_source_composition(model,b.envelope(),native.envelope())['native_source_correspondence'])
        fresh=fixture();fresh.request['idempotency']='fresh-read';bad=OLD.poison_proof(fresh.envelope(),'conversation-privacy',lambda p:p.update(outcome='refuse'))
        with self.assertRaises(v.Rejection):f.check_source_composition(model,bad,native.envelope())
    def test_source_composition_rejects_revoked_current_metadata(self):
        revoked=fixture('conversation.revoke');model=v.Model(revoked.database(),SCHEMAS);model.apply(revoked.envelope())
        b=fixture();b.request['idempotency']='later-read';p=f.project_sources(b.database(),b.ref('history','history'));native=consume_projection(b,p)
        with self.assertRaises(v.Rejection) as error:f.check_source_composition(model,b.envelope(),native.envelope())
        self.assertEqual(error.exception.code,'source-current')
    def test_historical_read_replay_never_renews_consumption(self):
        b=fixture();model=v.Model(b.database(),SCHEMAS);old=b.envelope();historical=model.apply(old)
        revoke=fixture('conversation.revoke');revoke.request['idempotency']='revoke';model.apply(revoke.envelope())
        self.assertEqual(model.apply(old),historical)
        p=f.project_sources(b.database(),b.ref('history','history'));native=consume_projection(b,p)
        with self.assertRaises(v.Rejection) as error:f.check_source_composition(model,old,native.envelope())
        self.assertEqual(error.exception.code,'source-current')
    def test_composition_cannot_change_payload_under_replayed_identity(self):
        b=fixture();model=v.Model(b.database(),SCHEMAS);model.apply(b.envelope())
        changed=fixture();changed.request['actor']=ext('actor','other');e=fresh_proofs(changed.envelope())
        p=f.project_sources(changed.database(),changed.ref('history','history'));native=consume_projection(changed,p)
        with self.assertRaises(v.Rejection) as error:f.check_source_composition(model,e,native.envelope())
        self.assertEqual(error.exception.code,'idempotency-conflict')
    def test_composition_same_payload_fresh_predicates(self):
        b=fixture();model=v.Model(b.database(),SCHEMAS);e=b.envelope();model.apply(e)
        p=f.project_sources(b.database(),b.ref('history','history'));native=consume_projection(b,p)
        self.assertTrue(f.check_source_composition(model,fresh_proofs(e),native.envelope())['native_source_correspondence'])
    def test_wrong_native_cut_not_composable(self):
        b=fixture();p=f.project_sources(b.database(),b.ref('memory','memory'));native=consume_projection(b,p)
        with self.assertRaises(v.Rejection) as error:f.check_source_composition(v.Model(b.database(),SCHEMAS),b.envelope(),native.envelope())
        self.assertEqual(error.exception.code,'source-projection-cut')
    def test_memory_projection_session_and_ancestry(self):
        b=fixture();p=f.project_sources(b.database(),b.ref('memory','memory'));s=p['records'][0]['payload']
        self.assertEqual(s['origin'],'memory');self.assertEqual(s['session'],ext('session','original'))
        native=consume_projection(b,p);self.assertTrue(c.validate(native.envelope())['fixture_conformant'])
        self.assertIn(b.ref('source','text'),c.Database(native.database(),c.Schemas()).closure(native.request))
    def test_malformed_native_memory_cannot_project(self):
        for mode,code in [('single-parent','memory-merge-parents'),('missing-source','memory-merge-coverage')]:
            b=supplied_memory(mode)
            with self.assertRaises(v.Rejection) as error:f.project_sources(b.database(),b.request['memory'])
            self.assertEqual(error.exception.code,code)
    def test_valid_merged_memory_full_source_composition(self):
        b=supplied_memory();p=f.project_sources(b.database(),b.request['memory']);native=consume_projection(b,p)
        self.assertEqual(len(p['records'][-1]['payload']['sources']),2)
        self.assertTrue(f.check_source_composition(v.Model(b.database(),SCHEMAS),b.envelope(),native.envelope())['native_source_correspondence'])
    def test_same_content_messages_remain_distinct(self):
        b=fixture('conversation.append');e=b.envelope();m=v.Model(b.database(),SCHEMAS);r=m.apply(e);b.accept(e,r)
        turns,messages=v.branch_history(v.Database(b.database(),SCHEMAS),r['source'])
        history=b.add('history','complete',{'lineage':L.copy(),'conversation':'conversation','branch':r['source'],'turns':turns,'messages':messages})
        p=f.project_sources(b.database(),history);refs=p['records'][-1]['payload']['sources'];self.assertEqual(len(refs),2);self.assertNotEqual(refs[0],refs[1])
        self.assertTrue(c.validate(consume_projection(b,p).envelope())['fixture_conformant'])
    def test_repeated_content_history_memory_roundtrip(self):
        b=fixture('conversation.append');model=v.Model(b.database(),SCHEMAS);e=b.envelope();r=model.apply(e);b.accept(e,r)
        turns,messages=v.branch_history(v.Database(b.database(),SCHEMAS),r['source'])
        history=b.add('history','repeated-history',{'lineage':L.copy(),'conversation':'conversation','branch':r['source'],'turns':turns,'messages':messages})
        original=copy.deepcopy(next(x['payload'] for x in b.records if x['ref']==b.ref('memory','memory')))
        data={k:value for k,value in original.items() if k not in ('predecessor','decision','application')}
        data.update(history=history,history_entries=[{'message':mr,'source':b.ref('source','text')} for mr in messages])
        b.request={'operation':'memory.store','idempotency':'store-repeated','actor':ext('actor','caller'),'purpose':'remember history',
            'lineage':L.copy(),'target_id':'repeated-memory','expected':None,'data':data}
        e=b.envelope();stored=model.apply(e);b.accept(e,stored)
        b.request={'operation':'memory.retrieve','idempotency':'read-repeated','actor':ext('actor','caller'),'purpose':'retrieve history',
            'lineage':L.copy(),'memory':stored['source'],'session':ext('session','original'),'scope':ext('scope')}
        self.assertEqual(model.apply(b.envelope())['disposition'],'read')
        projected=f.project_sources(b.database(),stored['source']);sources=projected['records'][-1]['payload']['sources']
        self.assertEqual(len(sources),2);self.assertNotEqual(sources[0],sources[1])
        self.assertTrue(f.check_source_composition(model,b.envelope(),consume_projection(b,projected).envelope())['native_source_correspondence'])
        for mode in ['reverse','omit','wrong-source']:
            bad=copy.deepcopy(b)
            def change(p):
                if mode=='reverse':p['history_entries'].reverse()
                elif mode=='omit':p['history_entries'].pop()
                else:p['history_entries'][0]['source']=ext('source','wrong')
            bad.edit('memory','repeated-memory',change)
            with self.assertRaises(v.Rejection):f.project_sources(bad.database(),bad.ref('memory','repeated-memory'))
    def test_projection_requires_exact_history_bytes(self):
        b=fixture();bad=b.ref('history','history').copy();bad['digest']=c.digest('wrong')
        with self.assertRaises(v.Rejection):f.project_sources(b.database(),bad)
    def test_invalid_native_history_cannot_project(self):
        b=fixture().edit('history','history',lambda p:p.update(messages=[]))
        with self.assertRaises(v.Rejection):f.project_sources(b.database(),b.ref('history','history'))
    def test_projection_new_consumer_privacy_required(self):
        b=fixture();p=f.project_sources(b.database(),b.ref('history','history'));native=consume_projection(b,p);e=native.envelope()
        for role in ['privacy','lifecycle','export','authorization']:
            with self.assertRaises(v.Rejection):c.validate(OLD.poison_proof(e,role,lambda p:p.update(outcome='refuse')))
    def test_changed_projected_content_requires_new_exact_proofs(self):
        b=fixture();p=f.project_sources(b.database(),b.ref('history','history'));native=consume_projection(b,p);e=native.envelope()
        next(r for r in e['database']['records'] if r['ref']==p['records'][0]['ref'])['payload']['units'][0]['text']='tampered'
        with self.assertRaises(v.Rejection):c.validate(e)
    def test_projection_detached(self):
        b=fixture();data=b.database();before=copy.deepcopy(data);p=f.project_sources(data,b.ref('history','history'));p['records'][0]['payload']['units'].clear();self.assertEqual(data,before)
    def test_actual_execution_and_checkpoint_composition(self):
        b,trace,m,native,p=recovery_fixture();result=f.check_composition(trace,b.database(),native.envelope())
        self.assertTrue(result['ct06_correspondence']);self.assertEqual(result['pending_effects'],[ext('effect','possibly-dispatched')])
        self.assertFalse(result['continuation_applied']);self.assertFalse(result['resend_authorized'])
        self.assertEqual([r['payload']['phase'] for r in p['records'] if r['ref']['kind']=='execution'],['ready','running','suspending','suspended'])
        self.assertEqual(m.snapshot(),p['state']);cp=next(r['payload'] for r in p['records'] if r['ref']['kind']=='checkpoint')
        self.assertEqual(cp['effects'],b.ref('effects','effects'));self.assertEqual(cp['source']['revision'],'3')
    def test_tampered_projection_ref_rejected(self):
        b,trace,m,native,p=recovery_fixture();native.edit('execution','ct06/root',lambda q:q.update(ownership='55'))
        with self.assertRaises(v.Rejection) as error:f.check_composition(trace,b.database(),native.envelope())
        self.assertEqual(error.exception.code,'execution-projection')
    def test_wrong_checkpoint_payload_rejected(self):
        b,trace,m,native,p=recovery_fixture();cp=list(p['checkpoint_map'].values())[0]
        native.edit('checkpoint',cp['id'],lambda q:q.update(plan=ext('plan-watermark','fake')))
        with self.assertRaises(v.Rejection) as error:f.check_composition(trace,b.database(),native.envelope())
        self.assertEqual(error.exception.code,'execution-projection')
    def test_missing_and_changed_bundle(self):
        b,trace,m=trace_fixture();data=b.database();data['records']=[r for r in data['records'] if r['ref']['kind']!='source-bundle'];data['current']=[r for r in data['current'] if r['kind']!='source-bundle']
        with self.assertRaises(v.Rejection):f.replay(trace,data)
        b.edit('source-bundle','bundle',lambda p:p.update(plan=ext('plan-watermark')))
        with self.assertRaises(v.Rejection):f.replay(trace,b.database())
    def test_bundle_fence_requires_exact_lease_mapping(self):
        b,trace,m=trace_fixture();b.edit('source-bundle','bundle',lambda p:p.update(leases=[]))
        # Re-author trace from scratch so rejection concerns mapping rather than stale digests.
        fresh=f.ex.Machine();new=[]
        for i,old in enumerate(trace):
            req=copy.deepcopy(old['request']);req['expected']=fresh.current()
            if 'cuts' in req['data']:req['data']['cuts']=[f.bundle_cut(b.ref('source-bundle','bundle'))]
            e=E.oracle(req);self.assertEqual(fresh.apply(e)['path'],'A');new.append(e)
        with self.assertRaises(v.Rejection) as error:f.replay(new,b.database())
        self.assertEqual(error.exception.code,'bundle-fencing')
    def test_ct06_failed_predicate_never_emits_projection(self):
        b,trace,m=trace_fixture();bad=copy.deepcopy(trace);bad[-1]=E.oracle(bad[-1]['request'],{'old_owner_fenced':'unresolved'})
        p=f.replay(bad,b.database());self.assertEqual(p['results'][-1]['path'],'B');self.assertFalse(p['checkpoint_map'])
        self.assertEqual(p['records'][-1]['payload']['phase'],'suspending')
    def test_resume_once_with_new_fence(self):
        b,trace,m,native,p=recovery_fixture();self.assertTrue(f.check_composition(trace,b.database(),native.envelope())['ct06_correspondence'])
        req=E.request(m,'run.resume',identity='resume',data={'fencing':ext('fencing','new'),'cuts':[f.bundle_cut(b.ref('source-bundle','bundle'))]})
        req['lineage']=list(L.values());e=E.oracle(req);first=m.apply(e);self.assertEqual(first['path'],'A')
        self.assertEqual(m.apply(e),first);req2=E.request(m,'run.resume',identity='resume-again');req2['lineage']=list(L.values())
        before=m.snapshot();self.assertEqual(m.apply(E.oracle(req2))['path'],'B');self.assertEqual(m.snapshot(),before)
        projected=f.replay(trace+[e],b.database());latest=projected['records'][-1]['payload']
        self.assertEqual(latest['ownership'],'2');self.assertEqual(latest['lease'],ext('lease','new'));self.assertEqual(latest['phase'],'ready')
        # The old recovery envelope cannot claim the earlier suspended execution current.
        with self.assertRaises(v.Rejection) as error:f.check_composition(trace+[e],b.database(),native.envelope())
        self.assertEqual(error.exception.code,'execution-current')
    def test_recovery_old_fence_rejected(self):
        b,trace,m,native,p=recovery_fixture();native.request['fencing']=ext('fencing','old')
        with self.assertRaises(v.Rejection):f.check_composition(trace,b.database(),native.envelope())
    def test_migration_unknown_rejected(self):
        b,trace,m,native,p=recovery_fixture();q=native.request;q.update(provider=ext('binding','new'),migration_required=True)
        q['migration']=native.add('migration','migration',{'source_provider':ext('binding','old'),'target_provider':q['provider'],
            'checkpoint':q['checkpoint'],'source_cut':q['context'],'lease':q['lease'],'fencing':q['fencing'],'outcome':'unknown','reconciled':False})
        with self.assertRaises(v.Rejection):f.check_composition(trace,b.database(),native.envelope())
    def test_pending_effect_never_inferred_reconciled(self):
        b,trace,m,native,p=recovery_fixture();native.edit('effects','effects',lambda q:q.update(pending=[],reconciled=[ext('effect','possibly-dispatched')]))
        with self.assertRaises(v.Rejection):f.check_composition(trace,b.database(),native.envelope())
    def test_real_execution_observation_no_state_writer(self):
        b,trace,m,native,p=recovery_fixture();runs=[r['ref'] for r in p['records'] if r['ref']['kind']=='execution'];shared={'stream':ext('stream'),'projection':ext('projection'),'retention':ext('retention')}
        snapshot=native.add('snapshot','snapshot',shared|{'lineage':L.copy(),'sequence':'0','last_event':None,'sources':[runs[0]]})
        events=[];previous=None
        for i,r in enumerate(runs[1:],1):
            previous=native.add('event','event-'+str(i),shared|{'sequence':str(i),'previous':previous,'source':r});events.append(previous)
        native.request={'operation':'reconnect','actor':ext('actor'),'purpose':'observe','snapshot':snapshot,'events':events,'cursor':{'stream':ext('stream'),'sequence':'0','event':None}}
        before=m.snapshot();r=f.check_composition(trace,b.database(),native.envelope());self.assertFalse(r['execution_state_changed']);self.assertEqual(r['sources'],[runs[-1]]);self.assertEqual(before,m.snapshot())
        native.request['events']=events[1:];r=f.check_composition(trace,b.database(),native.envelope());self.assertTrue(r['gap_detected']);self.assertFalse(r['execution_state_changed'])
    def test_projection_trace_detached(self):
        b,trace,m=trace_fixture();before=copy.deepcopy(trace);r=f.replay(trace,b.database());r['state']['runs'].clear();self.assertEqual(trace,before);self.assertTrue(m.snapshot()['runs'])


if __name__=='__main__':unittest.main()
