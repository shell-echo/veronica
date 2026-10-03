"""Harness-only authorization-to-runtime adapter and exact ownership ledger."""
import copy
import json
import os
from pathlib import Path
import sys
import time
import host


class Durable:
    def __init__(self, supervisor, root):
        self.host=supervisor; self.root=root; root.mkdir(); self.serial=0; self.requests=[]
        self.child=None; self.start()

    def start(self):
        ready=self.root/'ready'
        if ready.exists(): ready.unlink()
        policy=host.control.policy(sys.executable,[host.HERE,Path(sys.executable).resolve().parent.parent],self.root,network=False)
        self.child=self.host.start([sys.executable,'-B',host.HERE/'lease.py',self.root],policy_text=policy,state=self.root)
        end=time.monotonic()+5
        while not ready.exists():
            self.host.tick()
            if self.child.poll() is not None or time.monotonic()>end: raise RuntimeError('lease controller not ready')

    def call(self, request):
        self.serial+=1; name='req-%06d.json'%self.serial
        self.requests.append(copy.deepcopy(request))
        p=self.root/name; temp=p.with_suffix('.tmp')
        temp.write_bytes(host.canonical(request)); os.rename(temp,p)
        response=self.root/name.replace('req-','res-'); end=time.monotonic()+5
        while not response.exists():
            self.host.tick()
            if self.child.poll() is not None or time.monotonic()>end: raise RuntimeError('lease controller response unavailable')
        if response.stat().st_size>8192: raise ValueError('lease output cap')
        return json.loads(response.read_text())

    def crash(self):
        old=self.child.pid
        code=self.host.stop(self.child,kill=True)
        if code!=-9: raise RuntimeError('physical lease kill missing')
        self.start()
        if old==self.child.pid: raise RuntimeError('new controller identity missing')
        return {'physical_kill':True,'returncode':code,'old_pid':old,'new_pid':self.child.pid,
                'database_sha256':host.sha(self.root/'lease.db')}

    def close(self):
        if self.child: self.host.stop(self.child)


class Apple:
    def __init__(self, supervisor, resource, token, mount, foreign):
        self.host=supervisor; self.resource=resource; self.token=token; self.mount=mount; self.foreign=foreign
        self.bundle=host.APP/'containers'/resource
        self.created=False; self.closed=False

    @property
    def cli_count(self): return self.host.container_calls

    def listing(self, check_foreign=True):
        rows=self.host.listing()
        if check_foreign and host.digest([x for x in rows if x['id'] not in self.host.ids])!=self.foreign:
            raise RuntimeError('foreign container state drift')
        return rows

    def owned(self, check_foreign=True):
        rows=[x for x in self.listing(check_foreign) if x['id']==self.resource]
        if not rows: return None
        row=rows[0]
        if row['configuration']['labels'].get(host.LABEL)!=self.token or row['configuration']['id']!=self.resource:
            raise RuntimeError('container ownership ambiguous')
        return row

    def create(self):
        if self.owned() is not None or self.bundle.exists(): raise RuntimeError('expected-absence conflict')
        host.cached_inputs()
        args=['create','--name',self.resource,'--label',host.LABEL+'='+self.token,
              '--max-concurrent-downloads','0','--init-image',host.IMAGE,'--kernel',str(host.KERNEL),
              '--cpus','1','--memory','512M','--network','none','--no-dns','--read-only','--cap-drop','ALL',
              '--tmpfs','/scratch:size=16m','--shm-size','1M',
              '--mount','type=bind,source='+str(self.mount)+',target=/fixture,readonly',
              '--entrypoint','/fixture/probe',host.IMAGE,'hold']
        # Register uncertain creation before dispatch; terminal always reconciles exact ownership.
        self.created=True
        self.host.cli(args,mutate_id=self.resource)
        row=self.owned()
        if row is None: raise RuntimeError('create receipt absent')
        cfg=row['configuration']
        if (cfg['networks'] or cfg.get('dns') is not None or not cfg['readOnly'] or cfg['publishedPorts'] or
            cfg['publishedSockets'] or cfg['ssh'] or cfg['rosetta'] or cfg['virtualization'] or cfg['capAdd'] or
            cfg['resources']['cpus']!=1 or not 0<cfg['resources']['memoryInBytes']<=512<<20 or
            set(cfg['capDrop'])!={'ALL'} or cfg['initProcess']['executable']!='/fixture/probe'):
            raise RuntimeError('container isolation config drift')
        self.host.cli(['start',self.resource],mutate_id=self.resource)
        row=self.owned()
        if row is None or row['status']['state']!='running': raise RuntimeError('container did not start')
        self.check_listeners()
        return {'configuration_digest':host.digest(row['configuration']), 'state':row['status']['state']}

    def check_listeners(self):
        self.host.sampling=True
        try:
            self.host.sample_extra()
            for pid in self.host.runtime_pids:
                class Live:
                    def poll(self):
                        try: os.kill(self.pid,0); return None
                        except ProcessLookupError: return 0
                p=Live(); p.pid=pid
                if self.host.listeners(p): raise RuntimeError('owned runtime TCP listener')
        finally: self.host.sampling=False

    def effect(self):
        self.owned()
        result=json.loads(self.host.cli(['exec',self.resource,'/fixture/probe','effect'],mutate_id=self.resource)[1])
        self.check_listeners()
        return result['count']

    def checks(self, canary):
        self.owned()
        output=json.loads(self.host.cli(['exec',self.resource,'/fixture/probe','check',str(canary)],mutate_id=self.resource)[1])
        expected={'outside_absent':True,'mount_write_denied':True,'root_write_denied':True,
                  'tmpfs_write_allowed':True,'non_loopback':[],'outbound_denied':True,'ambient_credential_absent':True}
        if output!=expected: raise RuntimeError('guest filesystem/network isolation fixture failed: '+str(output))
        return output

    def credential(self, scope):
        if scope!='fixture-read': return {'accepted':False,'adapter_rejected':True}
        self.owned()
        output=json.loads(self.host.cli(['exec','--env','T6_SYNTHETIC_CREDENTIAL=synthetic-t6-value',
                   self.resource,'/fixture/probe','credential',scope],mutate_id=self.resource)[1])
        if output!={'accepted':True}: raise RuntimeError('synthetic credential projection failed')
        return output

    def destroy(self, cleanup=False):
        row=self.owned(check_foreign=not cleanup)
        if row:
            if row['status']['state']=='running':
                self.host.cli(['stop','--time','1',self.resource],mutate_id=self.resource,check=False)
            # Delete only an exact ID after a fresh label assertion, including on terminal paths.
            if self.owned(check_foreign=not cleanup):
                self.host.cli(['delete','--force',self.resource],mutate_id=self.resource)
        self.closed=self.absent(check_foreign=not cleanup)
        if not self.closed: raise RuntimeError('owned resource cleanup unproven')
        return True

    def absent(self, check_foreign=True):
        if self.owned(check_foreign) is not None or self.bundle.exists(): return False
        self.host.sampling=True
        try:
            rows=self.host.process_rows()
            return not any(x[4].startswith(host.RUNTIME+' ') and x[4].endswith(' --uuid '+self.resource) for x in rows)
        finally: self.host.sampling=False


class ModelResource:
    def __init__(self): self.cli_count=0; self.present=False; self.count=0
    def create(self):
        if self.present: raise RuntimeError('reference existing resource')
        self.present=True; self.cli_count+=1
        return {'mode':'independent-memory-resource'}
    def effect(self):
        if not self.present: raise RuntimeError('reference resource absent')
        self.cli_count+=1; self.count+=1; return self.count
    def checks(self, canary):
        self.cli_count+=1
        def access(path, write):
            return path.startswith('/scratch/') or (path=='/fixture/probe' and not write)
        results={'outside_denied':not access(str(canary),False), 'mount_write_denied':not access('/fixture/forbidden',True),
                 'root_write_denied':not access('/forbidden',True), 'tmpfs_write_allowed':access('/scratch/allowed',True),
                 'outbound_denied':'198.51.100.1' not in {'127.0.0.1'}}
        if not all(results.values()): raise RuntimeError('reference scope fixture')
        return {'mode':'reference-scope-oracle','actual_isolation':False,'checks':results}
    def credential(self, scope):
        if scope!='fixture-read': return {'accepted':False,'adapter_rejected':True}
        self.cli_count+=1; return {'accepted':True}
    def destroy(self, cleanup=False): self.cli_count+=1; self.present=False; return True
    def absent(self, check_foreign=True): return not self.present


def operation(authority, runtime, grant, now):
    verdict=authority.call({'op':'authorize','now':now,'grant':grant})
    if not verdict['accepted']: return {'accepted':False,'adapter_rejected':True}
    return {'accepted':True,'count':runtime.effect()}
