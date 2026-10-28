"""Bounded trusted-host management; only exact owned container IDs can mutate."""
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
def load_exact(name, path, expected):
    path=Path(path).resolve(strict=True)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected: raise ValueError('module digest drift: '+name)
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    if Path(module.__file__).resolve()!=path: raise ValueError('module origin drift')
    return module

control=load_exact('t6_locked_control',BASE/'t2_t3_bounded_runtime/control.py',
                   'e89e5b6ec259d3441234e0ec2f1383b304eeebfd7a333130fd466de8babd789d')

APP = Path('/Users/echo/Library/Application Support/com.apple.container')
CLI = Path('/usr/local/bin/container')
GOROOT = Path('/Users/echo/.local/share/mise/installs/go/1.26.8')
OBSERVER_PYTHON = Path('/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3.9')
RUNTIME = '/usr/local/libexec/container/plugins/container-runtime-linux/bin/container-runtime-linux'
IMAGE = 'ghcr.io/apple/containerization/vminit:0.45.0'
MANIFEST = '1fd7044462959fdb8851ceff94c172bb46f0e1635319f805e1ef9d8b1fe8bd73'
KERNEL = APP/'kernels/vmlinux-6.18.35-197-debug'
LABEL = 'org.veronica.tf00.remaining-t6'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1<<20), b''): h.update(data)
    return h.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def digest(value):
    return 'sha256:'+hashlib.sha256(canonical(value)).hexdigest()


def tree_digest(root):
    h=hashlib.sha256(); count=0
    for path in sorted(root.rglob('*')):
        if path.is_symlink(): raise ValueError('tool tree symlink')
        if not path.is_dir() and not path.is_file(): raise ValueError('tool tree special file')
        if path.is_file():
            h.update(path.relative_to(root).as_posix().encode()+b'\0'+sha(path).encode()+b'\0'); count+=1
    return {'sha256':h.hexdigest(), 'files':count}


def cached_inputs():
    snap=APP/'snapshots'/MANIFEST
    expected={snap/'snapshot':'56439c6537dc4b5ac230093e649b2f10acf91017a7a4ad900dfc23372d903cce',
              snap/'snapshot-info':'d584130dae0bfa543b73a232194f0aef36103cbbee98f2ad835eb47a3ab7ab1b',
              KERNEL:'fb2cfb79eb1ae19447a85d75682d7fa5cfec97e24beb2609a492b806e8072c8d'}
    # Exact local filename is pinned during technical preflight, before any create.
    for path, value in expected.items():
        if path.is_symlink() or not path.is_file() or sha(path)!=value: raise ValueError('cached input drift: '+str(path))
    return {str(p):v for p,v in expected.items()}


def shared_snapshot():
    expected=cached_inputs()
    locked=json.loads((HERE/'INPUTS.json').read_text())['host']
    expected.update({p:h for p,h in locked.items() if p.startswith(str(APP/'content/blobs')+'/')})
    expected[str(APP/'state.json')]=None
    result={}
    for name,expected_sha in expected.items():
        p=Path(name); st=p.lstat()
        if not stat.S_ISREG(st.st_mode): raise ValueError('shared input type drift')
        actual=sha(p)
        if expected_sha is not None and actual!=expected_sha: raise ValueError('shared content drift: '+name)
        result[name]=dict(sha256=actual,bytes=st.st_size,device=st.st_dev,inode=st.st_ino)
    return result


class Host(control.Processes):
    def __init__(self, root, ids):
        super().__init__(root, seconds=600)
        self.ids=set(ids); self.groups=set(); self.extra_last=0; self.sampling=False
        self.commands=[]; self.container_calls=0; self.runtime_pids=set(); self.owned_starts={}; self.owned_resources={}
        self.direct_usage=self.usage
        self.usage=self.budgeted_usage

    def budgeted_usage(self, pid, flavor, pointer):
        # macOS returns EPERM for its protected ps binary. This short-lived trusted observer
        # receives a reservation, not a fabricated RSS observation; its own reported RSS is
        # checked after collection before the process table can be consumed.
        if self.roles.get(pid)=='ps-observer' and any(p.pid==pid and p.poll() is None for p in self.children):
            item=ctypes.cast(pointer,ctypes.POINTER(control.Usage)).contents
            item.resident=64<<20
            return 0
        return self.direct_usage(pid,flavor,pointer)

    def grouped(self, argv, *, env=None, policy=None):
        if policy:
            p=self.root/('group-policy-'+str(len(self.children))+'.sb'); p.write_text(policy)
            argv=['/usr/bin/sandbox-exec','-f',str(p),*map(str,argv)]
        child=subprocess.Popen(list(map(str,argv)),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE,cwd=str(self.root),env=env or self.environment(self.root),
                               start_new_session=True,preexec_fn=control.child_limits)
        self.children.append(child); self.groups.add(child.pid); self.roles[child.pid]='group'
        self.logs[child.pid]=[bytearray(),bytearray()]
        for i,stream in enumerate((child.stdout,child.stderr)):
            os.set_blocking(stream.fileno(),False); self.selector.register(stream,selectors.EVENT_READ,(child,i))
        return child

    def process_rows(self):
        previous=self.sampling;self.sampling=True
        try: return self._process_rows()
        finally: self.sampling=previous

    def ps_rows(self, argv):
        p=super().start(argv,role='ps-observer')
        data=super().collect(p,seconds=3)
        rows=[]
        for line in data.splitlines():
            fields=line.strip().split(None,4)
            if len(fields)==5: rows.append((int(fields[0]),int(fields[1]),int(fields[2]),int(fields[3])*1024,fields[4]))
        measured=[row[3] for row in rows if row[0]==p.pid]
        if len(measured)!=1 or not 0<measured[0]<=64<<20: raise RuntimeError('ps self-RSS observation missing/outside reservation')
        self.stats['peak_ps_self_reported_rss']=max(self.stats.get('peak_ps_self_reported_rss',0),measured[0])
        self.stats['ps_memory_reservation_bytes']=64<<20
        return rows

    def _process_rows(self):
        rows=self.ps_rows(['/bin/ps','-axo','pid=,ppid=,pgid=,rss=,comm='])
        candidates=[str(row[0]) for row in rows if row[4]==RUNTIME]
        if not candidates: return rows
        # Keep one direct-child PID through exec and include that observer's own RSS.
        # No other process's argv is requested; the first table contains comm only.
        launcher='import os,sys;os.execve("/bin/ps",["/bin/ps","-p",str(os.getpid())+","+sys.argv[1],"-o","pid=,ppid=,pgid=,rss=,command="],dict(os.environ))'
        details=self.ps_rows([OBSERVER_PYTHON,'-I','-S','-B','-c',launcher,','.join(candidates)])
        commands={row[0]:row[4] for row in details if str(row[0]) in candidates}
        return [(*row[:4],commands.get(row[0],row[4])) for row in rows]

    def incarnation(self, pid):
        usage=control.Usage()
        if self.usage(pid,0,ctypes.byref(usage)):
            if ctypes.get_errno() in (3,): return None
            raise RuntimeError('owned process identity unavailable')
        return (usage.start,usage.resident)

    def attribute(self, rows):
        # Match the complete known argv form, including the vendor's optional debug suffix.
        alive={}
        for pid,start in list(self.owned_starts.items()):
            current=self.incarnation(pid)
            if current and current[0]==start: alive[pid]=self.owned_resources[pid]
        for pid,ppid,pgid,rss,command in rows:
            for identity in self.ids:
                expected=RUNTIME+' start --root '+str(APP/'containers'/identity)+' --uuid '+identity
                if command in (expected,expected+' --debug'):
                    alive[pid]=identity; self.runtime_pids.add(pid)
        changed=True
        while changed:
            changed=False
            for pid,ppid,pgid,rss,command in rows:
                if ppid in alive and pid not in alive: alive[pid]=alive[ppid];changed=True
        live={}
        for pid,identity in alive.items():
            current=self.incarnation(pid)
            if current:
                self.owned_starts[pid]=current[0]; self.owned_resources[pid]=identity
                live[pid]=identity
        return live

    def runtime_live(self, identity):
        return [pid for pid,owner in self.attribute(self.process_rows()).items() if owner==identity]

    def sample_extra(self):
        rows=self.process_rows(); runtime=self.attribute(rows)
        owned={p.pid for p in self.children if p.poll() is None}|set(runtime)
        owned.update(row[0] for row in rows if row[2] in self.groups)
        # Reserve configured guest RAM separately. Shared host brokers/daemon overhead is not
        # attributable per task and is expressly outside this observed-host-memory claim.
        guest_reservation=(512<<20) if runtime else 0
        rss=self.resident(os.getpid())+sum(row[3] for row in rows if row[0] in owned)+guest_reservation+(64<<20)
        count=len(owned)+2  # controller plus the just-reaped observer
        if count>8 or rss>4<<30: raise RuntimeError('T6 attributed-process/RSS plus guest cap')
        logical=allocated=0
        for root in [self.root,*[APP/'containers'/i for i in self.ids]]:
            if root.is_symlink(): raise RuntimeError('owned root symlink')
            for p in root.rglob('*'):
                st=p.lstat()
                if stat.S_ISREG(st.st_mode): logical+=st.st_size; allocated+=st.st_blocks*512
        if max(logical,allocated)>4<<30: raise RuntimeError('T6 owned disk cap')
        self.stats['peak_attributed_host_processes']=max(self.stats.get('peak_attributed_host_processes',0),count)
        self.stats['peak_host_rss_plus_guest_reservation']=max(self.stats.get('peak_host_rss_plus_guest_reservation',0),rss)
        self.stats['peak_owned_logical']=max(self.stats.get('peak_owned_logical',0),logical)
        self.stats['peak_owned_allocated']=max(self.stats.get('peak_owned_allocated',0),allocated)
        return rows

    def tick(self):
        super().tick()
        if not self.sampling and time.monotonic()-self.extra_last>=1:
            self.sampling=True
            try: self.sample_extra(); self.extra_last=time.monotonic()
            finally: self.sampling=False

    def cli(self, args, *, mutate_id=None, check=True):
        if mutate_id is not None:
            if mutate_id not in self.ids or mutate_id not in args or args[0] not in ('create','start','exec','stop','delete'):
                raise ValueError('unowned CLI mutation')
            self.container_calls+=1
        elif args != ['list','--all','--format','json']:
            raise ValueError('unlisted read-only command')
        env={'PATH':'/usr/bin:/bin:/usr/local/bin','HOME':'/Users/echo','LANG':'C','TMPDIR':str(self.root)}
        child=self.start([CLI,*args],env=env,role='management')
        deadline=time.monotonic()+20
        try:
            while child.poll() is None or any(k.data[0] is child for k in self.selector.get_map().values()):
                if time.monotonic()>deadline: raise TimeoutError('CLI deadline')
                self.tick()
            out,err=self.logs[child.pid]
            # Foreign configuration stdout stays only in controller memory; never write it into raw.
            self.commands.append({'command':args[0],'owned_id':mutate_id,'returncode':child.returncode,
                                  'stdout_sha256':hashlib.sha256(out).hexdigest(), 'stderr_sha256':hashlib.sha256(err).hexdigest()})
            if check and child.returncode: raise RuntimeError('CLI '+args[0]+' failed: '+bytes(err[-2000:]).decode('utf8','replace'))
            return child.returncode,bytes(out).decode()
        finally:
            if child.poll() is None: self.stop(child,kill=True)

    def listing(self):
        result=json.loads(self.cli(['list','--all','--format','json'])[1])
        if not isinstance(result,list) or len({x['id'] for x in result})!=len(result): raise ValueError('invalid listing')
        return result

    def stop_groups(self):
        for child in self.children:
            if child.pid in self.groups:
                try: os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                child.wait(timeout=3)
        self.sampling=True
        try:
            rows=self.process_rows()
            if any(row[2] in self.groups for row in rows): raise RuntimeError('owned process group residue')
            self.groups.clear()
        finally: self.sampling=False


def build(host):
    output=host.root/'mount'; output.mkdir(); (host.root/'gocache').mkdir()
    env=host.environment(host.root)
    env.update(GOROOT=str(GOROOT),GOOS='linux',GOARCH='arm64',CGO_ENABLED='0',GOTOOLCHAIN='local',
               GOPROXY='off',GOSUMDB='off',GO111MODULE='off',GOENV='off',GOCACHE=str(host.root/'gocache'),
               GOPATH=str(host.root/'gopath'),GOTMPDIR=str(host.root),GOTELEMETRY='off')
    policy=control.policy(GOROOT/'bin/go',[GOROOT,HERE/'probe.go'],host.root,network=False)
    executables=[GOROOT/'pkg/tool/darwin_arm64'/x for x in ('compile','link','asm')]
    policy+='(allow process-fork)\n(allow process-exec '+' '.join('(literal '+control.literal(p)+')' for p in executables)+')\n'
    child=host.grouped([GOROOT/'bin/go','build','-p=1','-trimpath','-buildvcs=false','-o',output/'probe',HERE/'probe.go'],env=env,policy=policy)
    try: host.collect(child,seconds=90)
    finally: host.stop_groups()
    check_elf((output/'probe').read_bytes())
    (output/'probe').chmod(0o555)
    return output


def check_elf(data):
    import struct
    if len(data)<64 or data[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',data,18)[0]!=183:
        raise ValueError('expected ELF64 little-endian arm64')
    offset=struct.unpack_from('<Q',data,32)[0]; width,count=struct.unpack_from('<HH',data,54)
    if width!=56 or count>64 or offset+width*count>len(data): raise ValueError('ELF program header boundary')
    if any(struct.unpack_from('<I',data,offset+i*width)[0] in (2,3) for i in range(count)):
        raise ValueError('dynamic/interpreter ELF rejected')
