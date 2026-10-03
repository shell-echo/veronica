"""Explicit reviewed one-shot T5 transport/replacement experiment."""
import argparse
import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import selectors
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
import boundary

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
TRUSTED=BASE/'t2_t3_bounded_runtime'
sys.path.insert(0,str(TRUSTED))
import control
import terminal
ROOT=BASE.parents[1]
SEED=96
FAMILIES=('http-sse-provider','subprocess-stdio-provider')


def digest(value):return 'sha256:'+hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def candidate_digest():
    h=hashlib.sha256()
    for path in sorted([*HERE.rglob('*.py'),HERE/'INPUTS.json']):h.update(path.relative_to(HERE).as_posix().encode()+b'\0'+path.read_bytes()+b'\0')
    return h.hexdigest()


def preflight():
    for relative,sha in json.loads((HERE/'INPUTS.json').read_text()).items():
        if hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()!=sha:raise ValueError('input drift: '+relative)
    if sys.version_info[:3]!=(3,9,6):raise ValueError('host Python drift')
    spec=importlib.util.spec_from_file_location('t5_f1',BASE/'runner.py');module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    # Reuse exact accepted-consumption-only entry, never its consumed execution branch.
    p=subprocess.run([sys.executable,'-B',str(TRUSTED/'run.py')],capture_output=True,timeout=30)
    if p.returncode:raise ValueError('r24/input preflight failed')
    return module


def provider_policy(root,family):
    policy=control.policy(control.HOST_PYTHON,[control.HOST_PYTHON.parent.parent.parent],root,network=False,inbound=False)
    if family==FAMILIES[0]:
        policy+='(allow network-inbound network-outbound (literal '+control.literal(root/'provider.sock')+'))\n'
    return policy


def prepare_socket(path):
    if path.is_symlink():raise ValueError('socket symlink')
    if path.exists():
        if not stat.S_ISSOCK(path.lstat().st_mode):raise ValueError('unexpected socket-path occupant')
        path.unlink()


class Adapter:
    def __init__(self,ps,root,family,token):
        self.ps=ps;self.family=family;self.token=token;self.root=root;self.child=None;self.port=None;self.cursor=0
        root.mkdir();self.start()
    def start(self):
        name='http_provider.py' if self.family==FAMILIES[0] else 'stdio_provider.py'
        script=self.root/name;shutil.copyfile(HERE/name,script)
        runtime=control.HOST_PYTHON.parent.parent.parent
        policy=provider_policy(self.root,self.family)
        self.socket_path=self.root/'provider.sock'
        if self.family==FAMILIES[0]:prepare_socket(self.socket_path)
        if self.family==FAMILIES[0]:
            self.child=self.ps.start([control.HOST_PYTHON,'-I','-S','-B',script,self.token],policy_text=policy,state=self.root)
        else:
            policy_path=self.root/'policy.sb';policy_path.write_text(policy)
            self.child=subprocess.Popen(['/usr/bin/sandbox-exec','-f',str(policy_path),str(control.HOST_PYTHON),'-I','-S','-B',str(script)],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=self.root,env=self.ps.environment(self.root),preexec_fn=control.child_limits)
            self.ps.children.append(self.child);self.ps.roles[self.child.pid]='stdio';self.ps.logs[self.child.pid]=[bytearray(),bytearray()]
            os.set_blocking(self.child.stdin.fileno(),False)
            for index,stream in enumerate((self.child.stdout,self.child.stderr)):
                os.set_blocking(stream.fileno(),False);self.ps.selector.register(stream,selectors.EVENT_READ,(self.child,index))
        self.cursor=0;ready=json.loads(self.line())
        if self.family==FAMILIES[0]:
            if ready!={'ready':True,'socket':'provider.sock','token':self.token}:raise ValueError('HTTP readiness identity')
            if not stat.S_ISSOCK(self.socket_path.lstat().st_mode):raise ValueError('owned Unix socket absent')
            if self.ps.listeners(self.child)!=[]:raise ValueError('unexpected TCP listener')
        elif ready!={'ready':True}:raise ValueError('stdio readiness')
        self.ps.fixture_listeners[self.child.pid]=(['127.0.0.1:'+str(self.port)] if self.port else [])
    def line(self):
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            self.ps.tick();raw=self.ps.logs[self.child.pid][0];end=raw.find(b'\n',self.cursor)
            if end>=0:
                value=bytes(raw[self.cursor:end]);self.cursor=end+1;return value
            if self.child.poll() is not None:raise RuntimeError('provider exited')
        raise TimeoutError('provider response deadline')
    def request(self,request):
        if self.child.poll() is not None:raise RuntimeError('provider unavailable')
        body=json.dumps(request).encode()
        if len(body)>2048:raise ValueError('request cap')
        if self.family==FAMILIES[0]:
            c=http.client.HTTPConnection('localhost',timeout=2)
            try:
                c.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);c.sock.settimeout(2)
                previous=os.open('.',os.O_RDONLY)
                try:
                    os.chdir(self.root);c.sock.connect('provider.sock')
                finally:os.fchdir(previous);os.close(previous)
                c.request('POST','/invoke',body,headers={'X-Fixture-Token':self.token})
                response=c.getresponse();data=response.read(8193)
                if response.status!=200 or len(data)>8192:raise RuntimeError('HTTP transport')
                result=boundary.from_http(data,request['id'])
            finally:c.close()
        else:
            payload=body+b'\n'
            if os.write(self.child.stdin.fileno(),payload)!=len(payload):raise RuntimeError('short command write')
            result=boundary.from_stdio(self.line(),request['id'])
        self.ps.tick()
        for child in self.ps.children:
            if child.poll() is None and child.pid in self.ps.fixture_listeners:
                if self.ps.listeners(child)!=self.ps.fixture_listeners[child.pid]:raise RuntimeError('listener drift')
        return result
    def kill(self):
        pid=self.child.pid;rc=self.ps.stop(self.child,kill=True)
        if self.child.stdin:self.child.stdin.close()
        if rc!=-signal.SIGKILL:raise RuntimeError('physical process death missing')
        return {'pid':pid,'exit':rc}
    def close(self):
        self.ps.stop(self.child)
        if self.child.stdin:self.child.stdin.close()


def check(value,message):
    if not value:raise AssertionError(message)


def matrix(adapter,run_id,schedule):
    core=boundary.Consumer(adapter);observations=[]
    def note(name,value):observations.append({'fixture':name,'observed':value})
    check(core.invoke('first','alpha')==dict(id='first',status='completed',output='OK:ALPHA'),'ordinary result')
    note('normalized-result',core.facts[-1])
    first=dict(core.facts[-1]);check(core.invoke('first','alpha')==first,'duplicate changed result');note('idempotency',core.facts[-1])
    check(core.invoke('first','different')['status']=='conflict','identity binding');note('conflicting-payload',core.facts[-1])
    check(core.invoke('cancel','beta','cancel')['status']=='cancelled','cancel ack');check(core.invoke('cancel','beta')['status']=='cancelled','late result resurrected');note('cancel-and-late-invoke',core.facts[-1])
    for payload in ('INJECT_PRIVATE','INJECT_WRONG_ID'):
        before=list(core.facts)
        try:core.invoke(payload,payload)
        except ValueError:pass
        else:raise AssertionError('private/wrong identity accepted')
        check(core.facts==before,'rejected response changed facts');note(payload,{'rejected':True})
    # F1 selects duplicate delivery; response discard and process death are additional fixtures.
    for fault in [*schedule,'response-loss','consumer-restart']:
        if fault=='duplicate-delivery':
            a=core.invoke('scheduled-duplicate','delta');check(core.invoke('scheduled-duplicate','delta')==a,'duplicate')
            note(fault,{'result':a,'deliveries':2})
        elif fault=='response-loss':
            adapter.request(dict(id='lost',payload='lost',op='invoke')) # deliberately discard normalized response
            value=core.invoke('lost','lost');check(value['output']=='OK:LOST','reconcile same identity');note(fault,value)
        elif fault=='consumer-restart':
            prior=list(core.facts);death=adapter.kill()
            try:core.invoke('while-down','x')
            except RuntimeError:pass
            else:raise AssertionError('dead provider accepted')
            check(core.facts==prior,'transport failure changed consumer facts')
            adapter.start();core=boundary.Consumer(adapter);check(core.invoke('new-generation','gamma')['output']=='OK:GAMMA','restart')
            note(fault,dict(death=death,result=core.facts[-1]))
        else:raise ValueError('unsupported F1 fault')
    return observations


def replacement(a,b):
    consumer=boundary.Consumer(a);results=[]
    for adapter in (a,b,a):
        consumer.replace(adapter);results.append(consumer.invoke('replacement','portable'))
    check(len({digest(x) for x in results})==1,'replacement changes normalized result')
    return results


def reduce_result(r,f1):
    if r['errors'] or not r['cleanup'] or len(r['runs'])!=6 or len(r['replacement'])!=3:
        return 'unknown'
    if any(x['outcome']!='pass' for x in r['runs']):return 'unknown'
    if len({digest(x) for x in r['replacement']})!=1:return 'unknown'
    candidates=[]
    for family in FAMILIES:
        values=[x for x in r['runs'] if x['family']==family]
        expected='t5-'+('http' if family==FAMILIES[0] else 'stdio')+'-'
        if [v['index'] for v in values]!=[0,1,2] or [v['run_id'] for v in values]!=[expected+str(i) for i in range(3)]:return 'unknown'
        runs=[]
        for value in values:
            runs.append(f1.RunRecord('T5',family,'t5-'+('http-v1' if family==FAMILIES[0] else 'stdio-v1'),value['run_id'],value['index'],SEED,
                f1.RunOutcome.PASS,None,digest(value['observations']),tuple(value['schedule']),f1.ResourceEnvelope(2,4,4,6,0,0,tuple(f1.ListenerEndpoint('127.0.0.1',int(p.rsplit(':',1)[1])) for p in r['listener_endpoints']),3)))
        candidates.append(f1.CandidateRecord('T5',family,runs[0].candidate_id,tuple(runs)))
    return f1.derive_hypothesis('T5',candidates,True,True,False,None,False).value


def publish(r,f1,sig,output_dir=None):
    output_dir=output_dir or HERE
    # Raw record first. If storage itself fails, keep any immutable received record /
    # exclusive pending file, restore handlers and return nonzero; never invent a RESULT.
    try:
        terminal.exclusive_json(output_dir/'OBSERVATION.json',r)
        r['proposed_T5']='unknown'
        try:r['proposed_T5']=reduce_result(r,f1)
        except BaseException as exc:r['errors'].append('reduction: '+type(exc).__name__+': '+str(exc))
        terminal.exclusive_json(output_dir/'RESULT.json',r)
        return 0 if r['proposed_T5']=='pass' else 2
    finally:sig.__exit__(None,None,None)


def sandbox_checks(ps,root):
    canary=root/'forbidden';canary.write_text('synthetic')
    outcomes=[]
    for network in (False,True):
        state=root/('probe-http' if network else 'probe-stdio');state.mkdir()
        script=state/'probe.py';shutil.copyfile(HERE/'probe.py',script)
        pol=provider_policy(state,FAMILIES[0] if network else FAMILIES[1])
        child=ps.start([control.HOST_PYTHON,'-I','-S','-B',script,canary,'False'],policy_text=pol,state=state)
        value=json.loads(ps.collect(child,5));check(value=={'denied':5},'sandbox denials incomplete')
        outcomes.append(dict(network=network,**value))
    check(canary.read_text()=='synthetic','foreign canary modified')
    return outcomes


def predecessor(attempt):
    path=HERE/'RESULT.json' if attempt=='listen-probe' else HERE/'attempts/listen-probe/RESULT.json'
    r=json.loads(path.read_text())
    if r.get('proposed_T5')!='unknown' or r.get('cleanup') is not True or r.get('runs')!=[] or r.get('replacement')!=[] or len(r.get('errors',[]))!=1 or 'sandbox unexpectedly allowed operation' not in r['errors'][0]:
        raise ValueError('not the reviewed probe-failure predecessor')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(reviewed,attempt=None):
    f1=preflight()
    if reviewed!=candidate_digest():raise ValueError('reviewed digest mismatch')
    if attempt not in (None,'listen-probe','unix-http'):raise ValueError('unknown attempt')
    output_dir=HERE if attempt is None else HERE/'attempts'/attempt
    if (output_dir/'START.json').exists():raise RuntimeError('consumed invocation')
    if shutil.disk_usage(BASE).free<128<<20:raise RuntimeError('insufficient free disk before START')
    parent_digest=predecessor(attempt) if attempt else None
    if attempt:
        parent=HERE/'attempts'
        if parent.is_symlink():raise ValueError('attempt parent symlink')
        parent.mkdir(exist_ok=True)
        output_dir.mkdir() # reject every pre-existing attempt, including symlinks
    terminal.exclusive_json(output_dir/'START.json',{'candidate_digest':reviewed,'attempt':attempt,'predecessor_result_sha256':parent_digest})
    r={'candidate_digest':reviewed,'runs':[],'replacement':[],'errors':[],'cleanup':False};root=None;ps=None
    sig=terminal.Signals();sig.__enter__()
    try:
        signal.setitimer(signal.ITIMER_REAL,180)
        root=Path(tempfile.mkdtemp(prefix='.tf00-remaining-t5-',dir=BASE)).resolve();r['scratch']=str(root);ps=control.Processes(root,seconds=180)
        ps.fixture_ports=set();ps.fixture_listeners={}
        r['sandbox_checks']=sandbox_checks(ps,root)
        for family in FAMILIES:
            for index in range(3):
                run_id='t5-'+('http' if family==FAMILIES[0] else 'stdio')+'-'+str(index)
                a=Adapter(ps,root/run_id,family,run_id)
                # A schedule is a real ordered fault selection, never decorative metadata.
                schedule=list(f1.make_fault_schedule(SEED,index,1))
                record={'family':family,'index':index,'run_id':run_id,'schedule':schedule,'outcome':'unknown'};r['runs'].append(record)
                try:record['observations']=matrix(a,run_id,schedule);record['outcome']='pass'
                finally:a.close()
        # Same core instance survives A -> B -> A; only the injected adapter changes.
        a=Adapter(ps,root/'replace-http',FAMILIES[0],'replacement');b=Adapter(ps,root/'replace-stdio',FAMILIES[1],'replacement')
        try:
            r['replacement']=replacement(a,b)
        finally:a.close();b.close()
    except BaseException as exc:r['errors'].append(type(exc).__name__+': '+str(exc))
    finally:sig.finalizing()
    try:
        if ps:
            ps.close();r['resources']=ps.stats;r['reaped']=len(ps.children)
            r['listener_endpoints']=['127.0.0.1:'+str(port) for port in sorted(ps.fixture_ports)]
            for port in ps.fixture_ports:
                with socket.socket() as proof:proof.bind(('127.0.0.1',port))
        if root:shutil.rmtree(root)
        r['cleanup']=root is None or not root.exists()
    except BaseException as exc:r['errors'].append('cleanup: '+str(exc))
    return publish(r,f1,sig,output_dir)


def main():
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--reviewed-digest');p.add_argument('--attempt',choices=['listen-probe','unix-http']);a=p.parse_args()
    if a.execute:return execute(a.reviewed_digest,a.attempt)
    f1=preflight();print(json.dumps({'candidate_digest':candidate_digest(),'schedules':[f1.make_fault_schedule(SEED,i,1) for i in range(3)],'executed':False}))


if __name__=='__main__':raise SystemExit(main())
