#!/usr/bin/env python3
"""Default offline validation. Explicit reviewed dispatch is single-use."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import plistlib
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

import artifacts
import cases
import control
import model
import terminal

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = HERE.parent
R24 = ROOT / 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024'
CODE = ('bootstrap.py','target.py','model.py','import_boundary.py','polling.py','workflows_v1.py','workflows_v2.py')
START = HERE/'START.json'
RESULT = HERE/'RESULT.json'
OBSERVATION = HERE/'OBSERVATION.json'


def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def package_digest():
    paths=sorted([p for p in HERE.rglob('*.py')] + [HERE/'ARTIFACTS.json', HERE/'INPUTS.json'])
    h=hashlib.sha256()
    for p in paths:
        if p.is_symlink():
            raise ValueError('candidate symlink')
        h.update(p.relative_to(HERE).as_posix().encode()+b'\0'+p.read_bytes()+b'\0')
    return h.hexdigest()


def validate_inputs():
    inputs=json.loads((HERE/'INPUTS.json').read_text())
    for relative,expected in inputs.items():
        if artifacts.sha(ROOT/relative)!=expected:
            raise ValueError('input drift: '+relative)
    artifacts.evidence()
    argv=[sys.executable,'-B',str(R24/'verify_revision.py'),'--root',str(ROOT),
          '--expected-revision-id','veronica-blueprint-kernel-v1-revision-0024',
          '--expected-blueprint-digest','sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607',
          '--require-accepted','--trusted-authority-id','veronica-repository-owner',
          '--trusted-record-id','acc91327-c65a-45dd-a99b-c8e9f7ce74d0',
          '--trusted-record-digest','sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332']
    r=subprocess.run(argv,capture_output=True,timeout=30)
    if r.returncode or b'AcceptedConsumption verified' not in r.stdout:
        raise RuntimeError('r24 accepted consumption: '+r.stderr.decode())
    if platform.machine()!='arm64' or sys.version_info[:3]!=(3,9,6):
        raise RuntimeError('controller host drift')
    host=plistlib.loads(Path('/System/Library/CoreServices/SystemVersion.plist').read_bytes())
    if (host['ProductVersion'],host['ProductBuildVersion'])!=('26.6.2','25G83'):
        raise RuntimeError('host patch baseline changed: re-evaluate exposure')
    items=json.loads((HERE/'ARTIFACTS.json').read_text())
    transfers={x['name']:x for x in artifacts.evidence()['transfers']}
    if len(items)!=7 or sum(x['size'] for x in items)!=artifacts.MAX_TOTAL:
        raise ValueError('acquisition scope drift')
    for item in items:
        old=transfers[item['name']]
        if (item['sha256'],item['size'])!=(old['sha256'],old['bytes']):
            raise ValueError('artifact lock drift')
    return items


exclusive_json = terminal.exclusive_json


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        return s.getsockname()[1]


def bindable(port):
    try:
        with socket.socket() as s:
            s.bind(('127.0.0.1',port))
    except OSError:
        return False
    return True


class Temporal(cases.Reference):
    def __init__(self,env,subject,hypothesis):
        self.env=env
        super().__init__(env['store'],subject,hypothesis)
        self.workflow_id=subject
        self.version=1
        self.own_store=False
        self.owner_db='owner.sqlite'
        self.worker=None
        self.start_worker()
        self.client('start')

    def start_worker(self):
        self.worker=self.env['launch']('worker',{'queue':self.env['queue'],'version':self.version,'owner_db':self.owner_db})
        ready=self.env['processes'].ready(self.worker,{'worker':'ready','version':self.version})
        self.trace.append({'worker_ready':ready})

    def client(self,action,command=None,callback=None):
        request={'action':action,'workflow_id':self.workflow_id,'subject':self.subject,'queue':self.env['queue']}
        if command is not None:
            request['command']=command
        p=self.env['launch']('client',request)
        out=self.env['processes'].collect(p,45,callback)
        return json.loads(out)

    def apply(self,event,fault=None,timer=False):
        self.sequence+=1
        identity=self.subject+'-'+str(self.sequence)
        command=dict(identity=identity,event=event,timer=timer)
        if fault:
            command['fault']=fault
        killed=[]
        def tick():
            marker=self.env['state']/('fault-'+identity)
            if fault and marker.exists() and not killed:
                pid=self.worker.pid
                rc=self.env['processes'].stop(self.worker,kill=True)
                if rc!=-signal.SIGKILL:
                    raise RuntimeError('fault did not kill live worker')
                killed.append({'pid':pid,'exit':rc,'stage':marker.read_text()})
                self.start_worker()
        result=self.client('event',command,tick)
        if fault and not killed:
            raise RuntimeError('required physical crash not observed')
        self.trace.append({'event':event,'result':result,'fault':fault,'physical_fault':killed})
        return result

    def race(self,left,right):
        children=[]
        for event in (left,right):
            self.sequence+=1
            command=dict(identity=self.subject+'-'+str(self.sequence),event=event,timer=False)
            request=dict(action='event',workflow_id=self.workflow_id,subject=self.subject,
                         queue=self.env['queue'],command=command)
            children.append((event,self.env['launch']('client',request)))
        for event,p in children:
            result=json.loads(self.env['processes'].collect(p,45))
            self.trace.append({'event':event,'result':result,'concurrent_client_pid':p.pid})

    def pause_process(self):
        if self.worker.poll() is not None:
            raise RuntimeError('worker absent before pause')
        os.kill(self.worker.pid,signal.SIGSTOP)
        try:
            before=self.state()
            for _ in range(4):self.env['processes'].tick()
            if self.state()!=before:raise AssertionError('paused process changed authority')
        finally:
            if self.worker.poll() is None:os.kill(self.worker.pid,signal.SIGCONT)
        self.trace.append({'process_pause_resume_pid':self.worker.pid})

    def wait(self,timer):
        before=self.state()
        if timer:
            self.apply({'op':'observe','timer':True},timer=True)
        else:
            # No queued command while worker is absent; the workflow remains durable on server.
            self.env['processes'].stop(self.worker)
            for _ in range(4):
                self.env['processes'].tick()
            self.start_worker()
        if self.state()!=before:
            raise AssertionError('wait changed owner projection')

    def migrate(self):
        exported=self.store.export_checkpoint(self.subject)
        self.export_check(exported)
        old=self.worker.pid
        self.env['processes'].stop(self.worker)
        self.owner_db='migrated-'+self.subject+'.sqlite'
        self.store=model.Store(self.env['state']/self.owner_db)
        self.store.restore(self.subject,self.hypothesis,exported)
        self.own_store=True
        self.version=2
        self.start_worker()
        self.trace.append({'migration':{'source_pid':old,'target_pid':self.worker.pid,
                                        'source_version':1,'target_version':2,'export':exported}})

    def check_migration_format(self,result):
        if result.get('worker_checkpoint_format')!=model.CHECKPOINT_V2 or self.state()['checkpoint_format']!=model.CHECKPOINT_V2:
            raise AssertionError('v2 workflow patch/worker path not exercised')

    def disconnect(self,event):
        self.sequence+=1
        command=dict(identity=self.subject+'-'+str(self.sequence),event=event,timer=False)
        result=self.client('disconnect',command)
        self.trace.append({'transport_disconnect':result})

    def close(self):
        try:
            self.client('stop')
        finally:
            self.env['processes'].stop(self.worker)
            if self.own_store:self.store.close()


def sandbox_check(processes,root, *, account_lookup=False):
    # Canaries are task-owned siblings, not user data. Denial must be EPERM, not missing file.
    scratch=root/'host-check';scratch.mkdir()
    forbidden=root/'unavailable-canary';forbidden.write_text('synthetic')
    script=scratch/'check.py'
    script.write_text("""import errno,json,mmap,socket,subprocess,sys
result={}
for key,mode in [('file_read_denied','r'),('file_write_denied','w')]:
 try:
  open(sys.argv[1],mode)
 except PermissionError:
  result[key]=True
 else:
  raise RuntimeError('outside file access allowed')
try:
 s=socket.socket();s.settimeout(1);s.connect(('203.0.113.1',9))
except OSError as e:
 if e.errno!=errno.EPERM: raise
 result['public_connect_denied']=True
finally:
 s.close()
try:
 s=socket.socket();s.bind(('127.0.0.1',0));s.listen()
except OSError as e:
 if e.errno!=errno.EPERM: raise
 result['listener_denied']=True
finally:
 s.close()
try:
 subprocess.run(['/usr/bin/true'],check=True)
except PermissionError:
 result['child_exec_denied']=True
else:
 raise RuntimeError('child exec allowed')
with open('unlisted-native','w+b') as f:
 f.write(bytes(4096));f.flush()
 try:
  mmap.mmap(f.fileno(),4096,flags=mmap.MAP_PRIVATE,prot=mmap.PROT_READ|mmap.PROT_EXEC)
 except PermissionError:
  result['unlisted_native_mapping_denied']=True
 else:
  raise RuntimeError('writable native mapping allowed')
print(json.dumps(result))
""")
    runtime=control.HOST_PYTHON.parent.parent.parent
    text=control.policy(control.HOST_PYTHON,[runtime],scratch,network=True,account_lookup=account_lookup)
    p=processes.start([control.HOST_PYTHON,'-I','-S','-B',script,forbidden],policy_text=text,state=scratch)
    return json.loads(processes.collect(p,10))


def execute(reviewed):
    items=validate_inputs()
    if reviewed!=package_digest():
        raise ValueError('reviewed candidate digest mismatch')
    if START.exists() or RESULT.exists() or OBSERVATION.exists():
        raise RuntimeError('invocation already consumed; no automatic retry')
    record={'candidate_digest':reviewed,'qualification':'not-qualified','T2':'unknown','T3':'unknown',
            'transfers':[],'runs':[],'cleanup':False,'errors':[]}
    root=None
    processes=None;store=None;listener_ports=[];server=None
    signals=terminal.Signals()
    signals.__enter__()
    try:
        exclusive_json(START,{'candidate_digest':reviewed,'state':'consumed-before-acquisition'})
        root=Path(tempfile.mkdtemp(prefix='.t2t3-bounded-run-',dir=BASE)).resolve()
        record['scratch_root']=str(root)
        signal.setitimer(signal.ITIMER_REAL,1200)
        processes=control.Processes(root,seconds=6600)
        record['host_controls']=sandbox_check(processes,root)
        selected=root/'selected';selected.mkdir()
        downloads=root/'downloads';downloads.mkdir()
        scans={x['artifact']:x for x in artifacts.evidence()['scan']}
        roots=[]
        native_roots=[]
        projection_records=[]
        for index,item in enumerate(items):
            archive=artifacts.download(item,downloads,record['transfers'])
            dest=selected/str(index)
            artifacts.materialize(archive,dest,scans[item['name']]['manifest'])
            projected=root/('runtime-'+str(index))
            entries,natives=artifacts.project_runtime(dest,projected,index,scans[item['name']])
            roots.append(projected)
            native_roots.append(natives)
            projection_records.append({'artifact':item['name'],'members':len(entries),'manifest_digest':model.digest(entries)})
            archive.unlink()
        # Only reviewed immutable files are loaded; target cannot write selected/code roots.
        python=roots[0]/'python/bin/python3.12';python.chmod(0o555)
        cli=roots[1]/'temporal';cli.chmod(0o555)
        code=root/'code';code.mkdir()
        for name in CODE:
            shutil.copyfile(HERE/name,code/name);(code/name).chmod(0o444)
        state=root/'owner';state.mkdir()
        server_state=root/'server';server_state.mkdir()
        record['runtime_projection']=projection_records
        config=code/'bootstrap.json'
        stdlib=roots[0]/'python/lib/python3.12'
        config.write_text(json.dumps({'import_roots':[str(code),str(stdlib),str(stdlib/'lib-dynload'),*[str(p) for p in roots[2:]]],'code':str(code)}))
        config.chmod(0o444)
        # Acquisition is complete; the separate runtime deadline begins now.
        signal.setitimer(signal.ITIMER_REAL,5400)
        processes.deadline=time.monotonic()+5400
        processes.last_sample=time.monotonic()
        server_policy=control.policy(cli,[roots[1]],server_state,network=True,inbound=True,native_files=native_roots[1],account_lookup=True)
        python_policy=control.policy(python,[roots[0],*roots[2:],code],state,network=True,
                                     native_files=[p for i,group in enumerate(native_roots) if i!=1 for p in group])
        probe=processes.start([cli,'--version'],policy_text=server_policy,state=server_state)
        version=processes.collect(probe,10)
        if '1.9.1' not in version:
            raise RuntimeError('CLI version mismatch')
        record['cli_version']=version.strip()
        ports=[]
        while len(ports)<3:
            port=free_port()
            if port not in ports:ports.append(port)
        grpc,http,metrics=ports
        address='127.0.0.1:'+str(grpc)
        server=processes.start([cli,'--disable-config-env','--disable-config-file','--log-level','error',
                               'server','start-dev','--ip','127.0.0.1','--port',grpc,
                               '--http-port',http,'--metrics-port',metrics,'--headless',
                               '--namespace','veronica-tf00-t2t3-v1','--db-filename',server_state/'temporal.sqlite',
                               '--dynamic-config-value','frontend.enableServerVersionCheck=false'],
                              policy_text=server_policy,state=server_state)
        end=time.monotonic()+40
        stable=[]
        prior_listeners=None
        while True:
            processes.tick()
            if server.poll() is not None:
                raise RuntimeError('server exited before ready: '+bytes(processes.logs[server.pid][1][-4096:]).decode('utf-8','replace'))
            listeners=processes.listeners(server)
            if len(listeners)>6 or any(not x.startswith('127.0.0.1:') for x in listeners):
                raise RuntimeError('unexpected listener topology')
            if len(listeners)==6 and all('127.0.0.1:'+str(p) in listeners for p in ports):
                stable.append({'at':time.monotonic(),'endpoints':listeners})
                if prior_listeners!=listeners:stable=stable[-1:]
                if len(stable)>=3 and stable[-1]['at']-stable[0]['at']>=1:break
            else:stable=[]
            prior_listeners=listeners
            if time.monotonic()>end:raise TimeoutError('server readiness')
        if len(listeners)>6 or any(not x.startswith('127.0.0.1:') for x in listeners):
            raise RuntimeError('unexpected listener topology')
        listener_ports=[int(x.rsplit(':',1)[1]) for x in listeners]
        record['listeners']=listeners
        record['listener_readiness']=[stable[0],stable[len(stable)//2],stable[-1]]
        processes.expected_server=(server,listeners)
        processes.check_listeners()
        sequence=[0]
        def launch(mode,request):
            sequence[0]+=1
            path=state/('request-'+str(sequence[0])+'.json')
            path.write_text(json.dumps(dict(request,address=address)))
            return processes.start([python,'-I','-S','-B',code/'bootstrap.py',config,mode,state,path],
                                   policy_text=python_policy,state=state,role=mode)
        client=launch('client',{'action':'probe'})
        info=json.loads(processes.collect(client,30))
        if info['server_version']!='1.32.0' or info['sdk_version']!='1.33.0' or info['protobuf_version']!='7.36.2' or not info['default_runtime_rejected']:
            raise RuntimeError('runtime version/configuration mismatch')
        record['runtime_probe']=info
        record['qualification']='bounded-execution-preflight-passed-pending-review'
        store=model.Store(state/'owner.sqlite')
        manifest=json.loads((ROOT/'feasibility/tf00/t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json').read_text())
        reducer=load_module('tf00_reducer',BASE/'runner.py')
        def adapter_for(family,subject,hypothesis):
            if family=='python-state-machine-reference':
                return cases.Reference(store,subject,hypothesis)
            return Temporal(dict(store=store,state=state,processes=processes,launch=launch,
                                 queue='veronica-tf00-'+hypothesis.lower()+'-v1'),subject,hypothesis)
        def perform(destination,metadata,family,subject,hypothesis,operation):
            case_record=dict(metadata,outcome='unknown',trace=[])
            destination.append(case_record)
            adapter=adapter_for(family,subject,hypothesis)
            case_record['trace']=adapter.trace
            try:
                operation(adapter)
                case_record.update(outcome='pass',projection=model.projection(hypothesis,adapter.state()))
            except AssertionError as exc:
                case_record.update(outcome='fail',failure_code=metadata['veto'],assertion=str(exc),
                                   projection=model.projection(hypothesis,adapter.state()))
            finally:
                if isinstance(adapter,Temporal):adapter.close()
            processes.check_listeners()
        for hypothesis in ('T2','T3'):
            for family in ('python-state-machine-reference','temporal-server'):
                for run_index,run_id in enumerate(manifest['hypotheses'][hypothesis]['candidate_run_ids'][family]):
                    schedule=list(reducer.make_fault_schedule(cases.SCHEDULE_SEED,run_index,cases.SCHEDULE_WIDTH))
                    if set(schedule)!=cases.SCHEDULED_FAULTS:
                        raise ValueError('paired applicable fault schedule drift')
                    run={'run_id':run_id,'hypothesis':hypothesis,'family':family,'index':run_index,
                         'seed':cases.SCHEDULE_SEED,'fault_schedule':schedule,'scheduled_faults':[],'fixtures':[]}
                    record['runs'].append(run)
                    for slot,fault in enumerate(schedule):
                        metadata={'fault':fault,'slot':slot,'invariant':'Exactly one authoritative effect across the selected fault.',
                                  'veto':('timing-bypasses-lifecycle-fencing' if hypothesis=='T2' else 'resume-duplicates-semantic-effect')}
                        perform(run['scheduled_faults'],metadata,family,run_id+'-fault-'+str(slot),hypothesis,
                                lambda adapter:cases.scheduled_fault(fault,adapter))
                    for case_index,name in enumerate(manifest['hypotheses'][hypothesis]['fixtures']):
                        metadata=dict(cases.specification(hypothesis,name),name=name)
                        perform(run['fixtures'],metadata,family,run_id+'-'+str(case_index),hypothesis,
                                lambda adapter:(cases.t2 if hypothesis=='T2' else cases.t3)(name,adapter))
        record['experiment_execution']='completed-pending-independent-review'
    except BaseException as exc:
        record['errors'].append(type(exc).__name__+': '+str(exc))
    finally:
        signals.finalizing()
    def cleanup():
        if store:store.close()
        if processes:
            processes.expected_server=None
            record['resource_observation']=processes.stats
            processes.close()
            record['reaped_children']=len(processes.children)
        if not all(bindable(p) for p in listener_ports):
            raise RuntimeError('listener cleanup unavailable')
        if root:shutil.rmtree(root)
        record['cleanup']=root is None or not root.exists()
        if not record['cleanup']:record['residual_root']=str(root)
    def reduce(record):
        from reduce_result import reduce_result
        return reduce_result(record)
    try:
        return terminal.finalize(record,cleanup,reduce,OBSERVATION,RESULT)
    finally:
        signals.__exit__(None,None,None)


RECOVERIES = {
    'metadata-ancestor': ('RESULT.json', '04b52c112559c0b1a5c6f5e66d8d52a090f0d0f6a4ad10548dec391d3ab93f02'),
    'local-account': ('attempts/metadata-ancestor/RESULT.json', '1c964642b0c7c269a6f223dfa8db4109b6f2990408ac49451445fbf480869314'),
    'receipt-patch': ('attempts/local-account/RESULT.json', 'cb0868a365dd59b063dfba1198db67f5395f9eea1a17b5eba1e8ffcdd811d37c'),
}


def recovery_directory(attempt):
    relative, expected = RECOVERIES[attempt]
    predecessor = HERE/relative
    if artifacts.sha(predecessor) != expected:
        raise RuntimeError('recovery predecessor digest mismatch')
    original = json.loads(predecessor.read_text())
    expected_qualification = ('bounded-execution-preflight-passed-pending-review'
                              if attempt == 'receipt-patch' else 'not-qualified')
    if (not original.get('cleanup') or original.get('qualification') != expected_qualification
            or (attempt != 'receipt-patch' and original.get('runs'))):
        raise RuntimeError('recovery predecessor state mismatch')
    directory = HERE/'attempts'/attempt
    if any((directory/name).exists() for name in ('START.json','OBSERVATION.json','RESULT.json')):
        raise RuntimeError('invocation already consumed; no automatic retry')
    return directory


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--reviewed-digest')
    parser.add_argument('--attempt',choices=tuple(RECOVERIES))
    args=parser.parse_args()
    if args.execute:
        if args.attempt:
            global START, OBSERVATION, RESULT
            directory=recovery_directory(args.attempt)
            directory.mkdir(parents=True,exist_ok=True)
            START=directory/'START.json';OBSERVATION=directory/'OBSERVATION.json';RESULT=directory/'RESULT.json'
        return execute(args.reviewed_digest)
    validate_inputs()
    print(json.dumps({'offline_inputs':'verified','candidate_digest':package_digest(),'target_executed':False}))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
