import copy
import importlib.util
import json
from pathlib import Path
import signal
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import Mock, MagicMock, patch

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import run
import stdio_provider
import http_provider

spec=importlib.util.spec_from_file_location('t5_test_f1',run.BASE/'runner.py')
f1=importlib.util.module_from_spec(spec);sys.modules[spec.name]=f1;spec.loader.exec_module(f1)


class FakeAdapter:
    def __init__(self):self.jobs={};self.alive=True;self.starts=0;self.calls=[]
    def request(self,request):
        if not self.alive:raise RuntimeError('down')
        self.calls.append(request)
        return run.boundary.normalize(stdio_provider.apply(self.jobs,request),request['id'])
    def kill(self):self.alive=False;return {'pid':123,'exit':-signal.SIGKILL}
    def start(self):self.alive=True;self.jobs={};self.starts+=1


def complete_record():
    result={'errors':[],'cleanup':True,'runs':[],'replacement':[{'id':'same'}]*3,'listener_endpoints':[]}
    for family in run.FAMILIES:
        for i in range(3):
            result['runs'].append({'family':family,'index':i,'run_id':'t5-'+('http' if family==run.FAMILIES[0] else 'stdio')+'-'+str(i),
                'outcome':'pass','schedule':list(f1.make_fault_schedule(run.SEED,i,1)),'observations':[{'tested':True}]})
    return result


class OrchestrationTests(unittest.TestCase):
    def test_two_independent_state_engines_same_oracles(self):
        db=sqlite3.connect(':memory:');db.execute('CREATE TABLE jobs(id TEXT PRIMARY KEY,payload TEXT,status TEXT,output TEXT)')
        jobs={}
        try:
            for identity,payload,op,status,output in [('a','alpha','invoke','completed','OK:ALPHA'),
                    ('a','alpha','invoke','completed','OK:ALPHA'),('a','wrong','invoke','conflict',''),
                    ('b','beta','cancel','cancelled',''),('b','beta','invoke','cancelled','')]:
                request=dict(id=identity,payload=payload,op=op);expected=dict(id=identity,status=status,output=output)
                self.assertEqual(http_provider.apply(db,request),expected)
                self.assertEqual(stdio_provider.apply(jobs,request),expected)
        finally:db.close()

    def test_matrix_exercises_death_down_restart_and_adversaries(self):
        adapter=FakeAdapter();records=run.matrix(adapter,'offline',['duplicate-delivery'])
        self.assertEqual(len(records),9);self.assertEqual(adapter.starts,1)
        self.assertEqual(records[-1]['observed']['death']['exit'],-signal.SIGKILL)
        self.assertNotIn('while-down',[x['id'] for x in adapter.calls])

    def test_matrix_does_not_swallow_wrong_provider_result(self):
        adapter=FakeAdapter();adapter.request=Mock(return_value={'id':'first','status':'completed','output':'wrong'})
        with self.assertRaisesRegex(AssertionError,'ordinary'):run.matrix(adapter,'offline',[])

    def test_same_consumer_aba_and_replacement_mismatch(self):
        a=FakeAdapter();b=FakeAdapter();self.assertEqual(len(run.replacement(a,b)),3)
        self.assertEqual(len(a.calls),2);self.assertEqual(len(b.calls),1)
        b.request=Mock(return_value={'id':'replacement','status':'completed','output':'wrong'})
        with self.assertRaisesRegex(AssertionError,'replacement'):run.replacement(a,b)

    def test_reducer_count_identity_outcome_cleanup_and_error_gates(self):
        r=complete_record();self.assertEqual(run.reduce_result(r,f1),'pass')
        for change in ('family','count','id','index','error','cleanup','outcome','replacement'):
            r=complete_record()
            if change=='family':r['runs'][0]['family']='other'
            elif change=='count':r['runs'].pop()
            elif change=='id':r['runs'][0]['run_id']='foreign'
            elif change=='index':r['runs'][0]['index']=2
            elif change=='error':r['errors']=['injected']
            elif change=='cleanup':r['cleanup']=False
            elif change=='outcome':r['runs'][0]['outcome']='unknown'
            else:r['replacement'][0]={'id':'different'}
            self.assertEqual(run.reduce_result(r,f1),'unknown',change)
        r=complete_record();r['runs'][0]['schedule']=[]
        with self.assertRaises(ValueError):run.reduce_result(r,f1)

    def test_reduction_failure_writes_unknown_and_restores(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as tmp:
            root=Path(tmp);sig=MagicMock()
            with patch.object(run,'HERE',root),patch.object(run,'reduce_result',side_effect=ValueError('injected')):
                self.assertEqual(run.publish(complete_record(),f1,sig),2)
            self.assertTrue((root/'OBSERVATION.json').exists())
            r=json.loads((root/'RESULT.json').read_text());self.assertEqual(r['proposed_T5'],'unknown')
            self.assertIn('reduction:',r['errors'][0]);sig.__exit__.assert_called_once()

    def test_result_storage_failure_preserves_raw_and_restores(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as tmp:
            root=Path(tmp);sig=MagicMock();real=run.terminal.exclusive_json
            def publish(path,value):
                if path.name=='RESULT.json':raise OSError('disk failure')
                return real(path,value)
            with patch.object(run,'HERE',root),patch.object(run.terminal,'exclusive_json',side_effect=publish):
                with self.assertRaises(OSError):run.publish(complete_record(),f1,sig)
            self.assertTrue((root/'OBSERVATION.json').exists());self.assertFalse((root/'RESULT.json').exists())
            sig.__exit__.assert_called_once()

    def test_reviewed_digest_and_consumed_start_refuse_before_mutation(self):
        with patch.object(run,'preflight',return_value=f1),patch.object(run,'candidate_digest',return_value='locked'):
            with self.assertRaisesRegex(ValueError,'digest'):run.execute('wrong')
            with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as tmp:
                root=Path(tmp);(root/'START.json').write_text('{}\n')
                with patch.object(run,'HERE',root):
                    with self.assertRaisesRegex(RuntimeError,'consumed'):run.execute('locked')
                self.assertEqual(sorted(x.name for x in root.iterdir()),['START.json'])

    def test_execution_fixture_error_is_unknown_and_cleanup_runs(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as tmp:
            root=Path(tmp);ps=Mock();ps.children=[];ps.stats={}
            previous={s:signal.getsignal(s) for s in (signal.SIGALRM,signal.SIGINT,signal.SIGTERM)}
            with patch.object(run,'HERE',root),patch.object(run,'preflight',return_value=f1),patch.object(run,'candidate_digest',return_value='locked'),patch.object(run.control,'Processes',return_value=ps),patch.object(run,'sandbox_checks',return_value=[]),patch.object(run,'Adapter',side_effect=RuntimeError('fixture injection')):
                self.assertEqual(run.execute('locked'),2)
            r=json.loads((root/'RESULT.json').read_text())
            self.assertEqual(r['proposed_T5'],'unknown');self.assertTrue(r['cleanup'])
            self.assertIn('fixture injection',r['errors'][0]);ps.close.assert_called_once()
            self.assertFalse(Path(r['scratch']).exists())
            for signum,value in previous.items():self.assertEqual(signal.getsignal(signum),value)

    def test_correction_requires_exact_failed_predecessor_and_new_directory(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as tmp:
            root=Path(tmp)
            with patch.object(run,'HERE',root),patch.object(run,'preflight',return_value=f1),patch.object(run,'candidate_digest',return_value='locked'):
                with self.assertRaises(FileNotFoundError):run.execute('locked','listen-probe')
                r={'proposed_T5':'pass','cleanup':True,'runs':[],'replacement':[],'errors':['sandbox unexpectedly allowed operation']}
                (root/'RESULT.json').write_text(json.dumps(r))
                with self.assertRaises(ValueError):run.execute('locked','listen-probe')
                r['proposed_T5']='unknown';(root/'RESULT.json').write_text(json.dumps(r))
                (root/'attempts').mkdir();(root/'attempts/listen-probe').mkdir()
                with self.assertRaises(FileExistsError):run.execute('locked','listen-probe')
                self.assertFalse((root/'attempts/listen-probe/START.json').exists())

    def test_unix_policy_has_only_exact_socket_and_no_tcp_grant(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as tmp:
            root=Path(tmp).resolve();p=run.provider_policy(root,run.FAMILIES[0])
            self.assertIn('(allow network-inbound network-outbound (literal "'+str(root/'provider.sock')+'"))',p)
            self.assertNotIn('local tcp',p);self.assertNotIn('remote tcp',p)
            self.assertNotIn('allow network-',run.provider_policy(root,run.FAMILIES[1]))

    def test_unix_connect_success_and_failure_close_restore_cwd(self):
        a=self.adapter();a.family=run.FAMILIES[0];a.root=Path('/synthetic');a.token='x'
        req=dict(id='x',payload='x',op='invoke')
        for fail in (False,True):
            conn=Mock();sock=Mock();response=Mock();response.status=200
            response.read.return_value=b'event: result\ndata: {"data":{"id":"x","status":"completed","output":"OK"},"sqlite_driver":"stdlib"}\n\n'
            conn.getresponse.return_value=response
            if fail:sock.connect.side_effect=OSError('connection failure')
            with patch.object(run.http.client,'HTTPConnection',return_value=conn),patch.object(run.socket,'socket',return_value=sock) as factory,patch.object(run.os,'open',return_value=999),patch.object(run.os,'chdir') as chdir,patch.object(run.os,'fchdir') as restore,patch.object(run.os,'close') as close:
                if fail:
                    with self.assertRaises(OSError):a.request(req)
                else:self.assertEqual(a.request(req)['output'],'OK')
                factory.assert_called_once_with(run.socket.AF_UNIX,run.socket.SOCK_STREAM)
                sock.connect.assert_called_once_with('provider.sock');chdir.assert_called_once_with(a.root)
                restore.assert_called_once_with(999);close.assert_called_once_with(999);conn.close.assert_called_once()

    def test_restart_only_unlinks_known_socket_not_file_or_symlink(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as tmp:
            root=Path(tmp);p=root/'provider.sock';other=root/'keep';other.write_text('keep')
            p.write_text('not socket')
            with self.assertRaises(ValueError):run.prepare_socket(p)
            self.assertEqual(p.read_text(),'not socket');p.unlink();p.symlink_to(other)
            with self.assertRaises(ValueError):run.prepare_socket(p)
            p.unlink();self.assertEqual(other.read_text(),'keep')
        p=Mock();p.is_symlink.return_value=False;p.exists.return_value=True;p.lstat.return_value.st_mode=run.stat.S_IFSOCK
        run.prepare_socket(p);p.unlink.assert_called_once()

    def test_http_ready_requires_socket_and_no_tcp_listener(self):
        for mode,listeners in ((run.stat.S_IFREG,[]),(run.stat.S_IFSOCK,['*:12345'])):
            with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as tmp:
                ps=Mock();ps.fixture_listeners={};ps.listeners.return_value=listeners
                with patch.object(run.Adapter,'line',return_value=b'{"ready":true,"socket":"provider.sock","token":"x"}'),patch.object(run,'prepare_socket'),patch.object(run.Path,'lstat',return_value=Mock(st_mode=mode)):
                    with self.assertRaises(ValueError):run.Adapter(ps,Path(tmp)/'provider',run.FAMILIES[0],'x')

    def adapter(self):
        a=object.__new__(run.Adapter);a.family=run.FAMILIES[1];a.child=Mock();a.child.poll.return_value=None;a.child.pid=12
        a.child.stdin.fileno.return_value=99;a.ps=Mock();a.ps.children=[a.child];a.ps.fixture_listeners={12:[]}
        a.line=Mock(return_value=b'{"reply":{"id":"x","status":"completed","output":"OK"},"process_sequence":1}')
        a.ps.listeners.return_value=[];return a

    def test_stdio_short_write_and_listener_drift_rejected(self):
        a=self.adapter();req=dict(id='x',payload='x',op='invoke')
        with patch.object(run.os,'write',return_value=1):
            with self.assertRaisesRegex(RuntimeError,'short'):a.request(req)
        a.ps.listeners.return_value=['127.0.0.1:12345']
        with patch.object(run.os,'write',side_effect=lambda fd,payload:len(payload)):
            with self.assertRaisesRegex(RuntimeError,'drift'):a.request(req)

    def test_unavailable_child_and_line_eof_rejected(self):
        a=self.adapter();a.child.poll.return_value=1
        with self.assertRaisesRegex(RuntimeError,'unavailable'):a.request(dict(id='x',payload='x',op='invoke'))
        a.ps.logs={12:[bytearray(),bytearray()]};a.cursor=0
        with self.assertRaisesRegex(RuntimeError,'exited'):run.Adapter.line(a)


if __name__=='__main__':unittest.main()
