import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import adapter,fixtures,host,lease,reference,run


class Direct:
    def __init__(self): self.state=None
    def call(self,q): self.state,r=lease.step(self.state,q);return r
    def crash(self):
        self.state=json.loads(json.dumps(self.state));return {'test_only':True}


class MatrixTests(unittest.TestCase):
    def test_two_models_cover_frozen_fixtures(self):
        for factory in (Direct,reference.Reference):
            values=fixtures.matrix(factory(),adapter.ModelResource(),'test-resource','/host/canary')
            self.assertEqual(set(run.reducer().REQUIRED_FIXTURES),{x['fixture'] for x in values})
            for x in values:
                if x['fixture'] in run.reducer().NEGATIVE_PRE_CLI_FIXTURES:
                    self.assertEqual(x['cli_invocations_before'],x['cli_invocations_after'])

    def test_forgery_for_every_authority_dimension(self):
        for factory in (Direct,reference.Reference):
            a=factory();g=a.call(dict(op='acquire',now=0,expected=0,resource='res',subject='subject',scope='scope'))['state']
            for key in ('resource','subject','scope','generation','token','head'):
                wrong=dict(g);wrong[key]='forged'
                self.assertFalse(a.call(dict(op='authorize',now=1,grant=wrong))['accepted'])
            self.assertFalse(a.call(dict(op='authorize',now=10,grant=g))['accepted'])

    def test_bad_generation_never_calls_resource(self):
        a=Direct();g=a.call(dict(op='acquire',now=0,expected=0,resource='res',subject='s',scope='s'))['state']
        r=adapter.ModelResource();r.create();before=r.cli_count
        self.assertFalse(adapter.operation(a,r,dict(g,generation=99),1)['accepted'])
        self.assertEqual(before,r.cli_count)

    def test_corrupt_reference_cannot_pass_matrix(self):
        class Broken(reference.Reference):
            def call(self,q):
                value=super().call(q)
                if q['op']=='authorize': value['accepted']=True
                return value
        with self.assertRaises(AssertionError): fixtures.matrix(Broken(),adapter.ModelResource(),'r','/canary')

    def record(self):
        rows=[]
        for family in run.CANDIDATES:
            for i in range(3):
                available=family in ('apple-container','t6-reference-harness')
                obs=fixtures.matrix(Direct(),adapter.ModelResource(),'r','/canary') if available else [dict(fixture=x) for x in run.reducer().REQUIRED_FIXTURES]
                rows.append(dict(family=family,index=i,run_id='t6-'+family+'-'+str(i),candidate_available=available,
                                 outcome='pass' if available else 'unknown',observations=obs))
        return dict(errors=[],cleanup=True,runs=rows)

    def test_baseline_positive_and_unavailable_families(self): self.assertEqual('pass',run.reduce_result(self.record()))
    def test_missing_duplicate_identity_and_unknown_do_not_pass(self):
        for mode in range(5):
            r=self.record()
            if mode==0:r['runs'].pop()
            elif mode==1:r['runs'][1]['run_id']=r['runs'][0]['run_id']
            elif mode==2:r['runs'][0]['outcome']='unknown'
            elif mode==3:r['cleanup']=False
            else:r['errors']=['unproven']
            self.assertEqual('unknown',run.reduce_result(r))
    def test_incomplete_fixture_does_not_pass(self):
        r=self.record();r['runs'][0]['observations'].pop();self.assertEqual('unknown',run.reduce_result(r))
    def test_precli_bypass_rejected_by_baseline(self):
        r=self.record();o=next(x for x in r['runs'][0]['observations'] if x['fixture']=='stale-token-after-renew')
        o['cli_invocations_after']+=1
        with self.assertRaises(ValueError):run.reduce_result(r)


class OwnershipTests(unittest.TestCase):
    def test_wrong_label_never_deletes(self):
        class Fake:
            ids={'mine'}
            def listing(self):return [dict(id='mine',configuration=dict(id='mine',labels={host.LABEL:'foreign'}))]
            def cli(self,*a,**k):raise AssertionError('must not mutate')
        a=adapter.Apple(Fake(),'mine','token',Path('/unused'),'x')
        with self.assertRaisesRegex(RuntimeError,'ownership'): a.destroy(cleanup=True)
    def test_unregistered_mutation_is_refused_before_spawn(self):
        h=object.__new__(host.Host);h.ids={'mine'}
        with self.assertRaises(ValueError):h.cli(['delete','foreign'],mutate_id='foreign')
    def test_uncertain_absence_bundle_still_present_not_absent(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            a=adapter.Apple(None,'mine','token',Path('/unused'),'x');a.bundle=Path(d)
            with patch.object(a,'owned',return_value=None): self.assertFalse(a.absent())
    def test_credential_wrong_scope_has_no_cli(self):
        a=adapter.Apple(None,'mine','token',Path('/unused'),'x')
        self.assertFalse(a.credential('wrong')['accepted'])


class BoundaryTests(unittest.TestCase):
    def test_static_elf_rejects_dynamic_and_other_arch(self):
        b=bytearray(120);b[:6]=b'\x7fELF\x02\x01';struct.pack_into('<H',b,18,183)
        struct.pack_into('<Q',b,32,64);struct.pack_into('<HH',b,54,56,1)
        host.check_elf(b)
        for value in (2,3):
            struct.pack_into('<I',b,64,value)
            with self.assertRaises(ValueError):host.check_elf(b)
        struct.pack_into('<I',b,64,1);struct.pack_into('<H',b,18,62)
        with self.assertRaises(ValueError):host.check_elf(b)
    def test_tool_tree_drift_and_symlink(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            p=Path(d);(p/'a').write_text('a');before=host.tree_digest(p);(p/'a').write_text('b')
            self.assertNotEqual(before,host.tree_digest(p));(p/'link').symlink_to('a')
            with self.assertRaises(ValueError):host.tree_digest(p)
    def test_terminal_expiration_is_not_an_exception(self):
        with self.assertRaises(run.TerminalTimeout):run.terminal_expired(None,None)
        self.assertFalse(issubclass(run.TerminalTimeout,Exception))
    def test_raw_precedes_reduction_and_failure_stays_unknown(self):
        order=[]
        with patch.object(run.signal,'signal'),patch.object(run.signal,'setitimer'),patch.object(run.terminal,'exclusive_json',side_effect=lambda p,v:order.append((p.name,copy.deepcopy(v)))),patch.object(run,'reduce_result',side_effect=ValueError('bad')):
            r=dict(errors=[],cleanup=False,runs=[])
            self.assertEqual(2,run.finish(r,None,None,[],[],None,None))
        self.assertEqual(['OBSERVATION.json','RESULT.json'],[x[0] for x in order]);self.assertEqual('unknown',order[-1][1]['proposed_T6'])

class CorrectionTests(unittest.TestCase):
    def test_each_operation_requires_valid_current_resource_grant(self):
        a=Direct();g=a.call(dict(op='acquire',now=0,expected=0,resource='res',subject='s',scope='scope'))['state']
        class NoDispatch:
            resource='res'
            def __getattr__(self,name): raise AssertionError('invalid grant reached '+name)
        gate=adapter.Gate(a,NoDispatch(),'res')
        bads=[None,dict(g,subject='wrong'),dict(g,scope='wrong'),dict(g,token='old'),dict(g,resource='other')]
        for action in ('create','effect','checks','credential','destroy'):
            for bad in bads: self.assertFalse(gate.perform(bad,1,action)['accepted'])
            self.assertFalse(gate.perform(g,10,action)['accepted'])

    def test_fencing_rechecked_at_native_dispatch(self):
        a=Direct();g=a.call(dict(op='acquire',now=0,expected=0,resource='res',subject='s',scope='scope'))['state']
        r=adapter.Apple(None,'res','label',Path('/unused'),'x')
        gate=adapter.Gate(a,r,'res')
        original=a.call
        def revoke(q):
            out=original(q)
            if out['accepted']: a.state=dict(a.state,active=False)
            return out
        with patch.object(a,'call',side_effect=revoke),patch.object(r,'owned',return_value={}):
            with self.assertRaises(PermissionError):gate.perform(g,1,'effect')

    def test_debug_runtime_descendants_orphans_and_pid_reuse(self):
        h=object.__new__(host.Host);h.ids={'mine'};h.owned_starts={};h.owned_resources={};h.runtime_pids=set()
        current={100:(10,1000),101:(11,1000)};h.incarnation=lambda pid:current.get(pid)
        command=host.RUNTIME+' start --root '+str(host.APP/'containers/mine')+' --uuid mine --debug'
        rows=[(100,1,100,1000,command),(101,100,101,1000,'helper')]
        self.assertEqual({100:'mine',101:'mine'},h.attribute(rows))
        del current[100]
        self.assertEqual({101:'mine'},h.attribute([(101,1,101,1000,'helper')]))
        current[101]=(99,1000)
        self.assertEqual({},h.attribute([(101,1,101,1000,'foreign')]))

    def test_late_create_negative_listing_stays_unknown_then_labelled_cleanup(self):
        class Fake:
            ids={'mine'};sampling=False
            rows=[];count=0
            def listing(self):return self.rows
            def runtime_live(self,identity):return []
            def tick(self):pass
            def cli(self,args,**kw):self.count+=1;self.rows=[];return (0,'')
        h=Fake();a=adapter.Apple(h,'mine','token',Path('/unused'),'x');a.create_uncertain=True
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            a.bundle=Path(d)/'absent'
            with self.assertRaisesRegex(RuntimeError,'cleanup unproven'):a.destroy(cleanup=True)
            self.assertEqual(0,h.count);self.assertTrue(a.create_uncertain)
            h.rows=[dict(id='mine',configuration=dict(id='mine',labels={host.LABEL:'token'}),status=dict(state='stopped'))]
            self.assertTrue(a.destroy(cleanup=True));self.assertFalse(a.create_uncertain);self.assertEqual(1,h.count)

    def test_exact_module_loader_ignores_ambient_name_and_checks_digest(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            p=Path(d)/'m.py';p.write_text('value=17\n');sha=host.sha(p)
            with patch.dict(sys.modules,{'fixture_exact':object()}):
                m=host.load_exact('fixture_exact',p,sha);self.assertEqual(17,m.value)
            p.write_text('value=19\n')
            with self.assertRaises(ValueError):host.load_exact('fixture_exact',p,sha)

    def test_shared_blob_drift_is_not_hidden_by_unchanged_state(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            root=Path(d);blob=root/'content/blobs/a';blob.parent.mkdir(parents=True);blob.write_bytes(b'initial')
            (root/'state.json').write_text('{}');(root/'INPUTS.json').write_text(json.dumps({'host':{str(blob):host.sha(blob)}}))
            with patch.object(host,'APP',root),patch.object(host,'HERE',root),patch.object(host,'cached_inputs',return_value={}):
                initial=host.shared_snapshot();self.assertEqual(2,len(initial))
                blob.write_bytes(b'changed')
                with self.assertRaises(ValueError):host.shared_snapshot()

    def terminal_fault(self, failure):
        class Fake:
            children=[];ids=set();stats={};commands=[];owned_resources={};owned_starts={}
            class Selector:
                def get_map(self):return {}
            selector=Selector()
            def stop_groups(self):pass
            def listing(self):
                if failure=='listing':raise OSError('listing unavailable')
                return []
            def close(self):
                if failure=='close':raise OSError('close failure')
        outputs=[]
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            r=dict(errors=[],cleanup=False,runs=[]);root=Path(d)/'scratch';root.mkdir()
            with patch.object(run.signal,'signal'),patch.object(run.signal,'setitimer'),patch.object(host,'shared_snapshot',return_value={}),patch.object(run.terminal,'exclusive_json',side_effect=lambda p,v:outputs.append((p.name,copy.deepcopy(v)))):
                if failure=='remove':
                    with patch.object(run.shutil,'rmtree',side_effect=OSError('remove failure')):run.finish(r,Fake(),root,[],[],{},host.digest([]))
                else:run.finish(r,Fake(),root,[],[],{},host.digest([]))
            self.assertTrue(root.exists());self.assertFalse(outputs[0][1]['cleanup'])
            self.assertEqual('unknown',outputs[1][1]['proposed_T6']);self.assertTrue(outputs[1][1]['errors'])
    def test_close_failure_publishes_unknown(self):self.terminal_fault('close')
    def test_remove_failure_publishes_unknown(self):self.terminal_fault('remove')
    def test_final_listing_failure_publishes_unknown(self):self.terminal_fault('listing')
    def test_storage_failure_never_publishes_success(self):
        for failed in ('OBSERVATION.json','RESULT.json'):
            names=[]
            def publish(p,value):
                names.append(p.name)
                if p.name==failed:raise OSError('disk failure')
            with patch.object(run.signal,'signal'),patch.object(run.signal,'setitimer'),patch.object(run.terminal,'exclusive_json',side_effect=publish):
                with self.assertRaises(OSError):run.finish(dict(errors=[],cleanup=False,runs=[]),None,None,[],[],None,None)
            self.assertEqual(failed,names[-1])

class PsObserverTests(unittest.TestCase):
    def test_real_readonly_observer_reports_self_rss_without_recursion(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            h=host.Host(Path(d),[])
            try:
                rows=h.process_rows()
                self.assertTrue(rows);self.assertIn(len(h.children),(1,2))
                self.assertGreater(h.stats['peak_ps_self_reported_rss'],0)
                self.assertLessEqual(h.stats['peak_ps_self_reported_rss'],64<<20)
                self.assertEqual(h.stats['ps_memory_reservation_bytes'],64<<20)
            finally:h.close()
    def test_argv_query_is_limited_to_exact_runtime_names(self):
        h=object.__new__(host.Host)
        rows=[(51,1,51,1024,host.RUNTIME),(52,1,52,1024,'/foreign/program')]
        with patch.object(h,'ps_rows',side_effect=[rows,[(51,1,51,1024,host.RUNTIME+' start --root owned --uuid owned')]]) as query:
            result=h._process_rows()
        self.assertEqual(query.call_args_list[0].args[0],['/bin/ps','-axo','pid=,ppid=,pgid=,rss=,comm='])
        self.assertEqual(query.call_args_list[1].args[0][-1],'51')
        self.assertEqual(result[1],rows[1])
    def test_no_runtime_does_not_request_any_argv(self):
        h=object.__new__(host.Host);rows=[(52,1,52,1024,'/foreign/program')]
        with patch.object(h,'ps_rows',return_value=rows) as query:
            self.assertEqual(h._process_rows(),rows)
        self.assertEqual(query.call_count,1)

    def test_reservation_never_applies_to_reused_pid(self):
        import ctypes
        h=object.__new__(host.Host);h.roles={77:'ps-observer'}
        class Child:
            pid=77
            def poll(self):return 0
        h.children=[Child()];h.direct_usage=lambda *args:19
        usage=host.control.Usage()
        self.assertEqual(19,h.budgeted_usage(77,0,ctypes.byref(usage)))

if __name__=='__main__':unittest.main()
