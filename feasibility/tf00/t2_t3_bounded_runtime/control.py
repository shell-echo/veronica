"""Task-local lifecycle and bounded process I/O for the synthetic experiment."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import resource
import selectors
import signal
import subprocess
import sys
import time

HOST_PYTHON = Path('/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3')
DYLD = Path('/System/Library/Sandbox/Profiles/dyld-support.sb')
DYLD_SHA = '06215a5d32689aefe395c29710e182eb54ba22162f50df8b4842290f8a19bf1c'


def literal(value):
    s = str(value)
    if not s.startswith('/') or any(c in s for c in ('"', '\\', '\n', '\r')):
        raise ValueError('unsafe policy path')
    return '"' + s + '"'


def policy(executable, read_roots, state, *, network):
    if hashlib.sha256(DYLD.read_bytes()).hexdigest() != DYLD_SHA:
        raise ValueError('system policy drift')
    executable = Path(executable).resolve(strict=True)
    reads = ' '.join('(subpath ' + literal(Path(p).resolve()) + ')' for p in read_roots)
    native = '(subpath "/System/Library") (subpath "/usr/lib") ' + reads
    lines = ['(version 1)', '(deny default)', '(import ' + literal(DYLD) + ')',
             '(allow syscall*)', '(allow sysctl-read)',
             '(allow process-exec (literal ' + literal(executable) + '))',
             '(allow file-read* ' + native + ' (subpath ' + literal(state) + ')'
             ' (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom"))',
             '(allow file-map-executable ' + native + ')',
             '(allow file-read-metadata (subpath "/Applications") (subpath "/System") (subpath "/usr"))',
             '(allow file-write* (subpath ' + literal(state) + '))']
    if executable == HOST_PYTHON.resolve():
        # Xcode's launcher execs the framework's Python.app executable.
        lines.append('(allow process-exec (literal ' + literal(HOST_PYTHON.parent.parent/'Resources/Python.app/Contents/MacOS/Python') + '))')
    if network:
        lines += ['(allow network-inbound (local tcp "localhost:*"))',
                  '(allow network-outbound (remote tcp "localhost:*"))']
    return '\n'.join(lines) + '\n'


def child_limits():
    for key,val in ((resource.RLIMIT_CORE,0), (resource.RLIMIT_NOFILE,256),
                    (resource.RLIMIT_FSIZE,256 << 20), (resource.RLIMIT_CPU,600)):
        resource.setrlimit(key, (val,val))


class Usage(ctypes.Structure):
    _fields_ = [('uuid', ctypes.c_ubyte*16)] + [(k,ctypes.c_uint64) for k in
        ('user','system','idle','interrupt','pageins','wired','resident','footprint','start','exit')]


class Processes:
    """Direct children only. Subject sandboxes deny fork and unlisted exec."""
    def __init__(self, root, seconds=5400):
        self.root = root
        self.deadline = time.monotonic()+seconds
        self.selector = selectors.DefaultSelector()
        self.children = []
        self.logs = {}
        self.stats = dict(samples=0, peak_rss=0, peak_children=0, max_sample_gap_seconds=0.0)
        self.last_sample = time.monotonic()
        self.last_scratch_sample = self.last_sample
        self.usage = ctypes.CDLL('/usr/lib/libproc.dylib', use_errno=True).proc_pid_rusage
        self.usage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
        self.usage.restype = ctypes.c_int
        if ctypes.sizeof(Usage)!=96 or Usage.resident.offset!=64 or Usage.start.offset!=80:
            raise RuntimeError('host ABI drift')

    def start(self, argv, *, policy_text=None, state=None, env=None):
        if time.monotonic() >= self.deadline:
            raise TimeoutError('aggregate deadline')
        if sum(p.poll() is None for p in self.children) >= 4:
            raise RuntimeError('direct child envelope')
        if policy_text:
            p = self.root / ('policy-' + str(len(self.children)) + '.sb')
            p.write_text(policy_text)
            argv = ['/usr/bin/sandbox-exec','-f',str(p),*map(str,argv)]
        child = subprocess.Popen(list(map(str,argv)), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, cwd=str(state or self.root),
                                 env=env or self.environment(state or self.root), preexec_fn=child_limits)
        self.children.append(child)
        self.logs[child.pid] = [bytearray(),bytearray()]
        for index,stream in enumerate((child.stdout, child.stderr)):
            os.set_blocking(stream.fileno(), False)
            self.selector.register(stream, selectors.EVENT_READ, (child,index))
        return child

    def environment(self, state):
        return {'PATH':'/usr/bin:/bin', 'HOME':str(state), 'TMPDIR':str(state), 'LANG':'C', 'GOMAXPROCS':'2'}

    def tick(self):
        now = time.monotonic()
        if now >= self.deadline:
            raise TimeoutError('aggregate deadline')
        for key,_ in self.selector.select(.05):
            child,index = key.data
            data = os.read(key.fileobj.fileno(), 65536)
            if not data:
                self.selector.unregister(key.fileobj)
                key.fileobj.close()
            else:
                log = self.logs[child.pid][index]
                if len(log)+len(data)>1<<20:
                    raise RuntimeError('child output cap')
                log.extend(data)
                if sum(len(v) for logs in self.logs.values() for v in logs)>16<<20:
                    raise RuntimeError('aggregate output cap')
        live = [p for p in self.children if p.poll() is None]
        rss = 0
        for p in live:
            usage = Usage()
            rc = self.usage(p.pid, 0, ctypes.byref(usage))
            if rc:
                if p.poll() is not None:
                    continue
                raise RuntimeError('resource sample unavailable')
            rss += usage.resident
        if now-self.last_scratch_sample >= 1:
            size = sum(p.lstat().st_size for p in self.root.rglob('*') if not p.is_symlink() and p.is_file())
            self.stats['peak_scratch'] = max(self.stats.get('peak_scratch',0),size)
            self.last_scratch_sample = now
            if size>4<<30:
                raise RuntimeError('scratch observed threshold')
        self.stats['samples'] += 1
        self.stats['peak_rss'] = max(self.stats['peak_rss'],rss)
        self.stats['peak_children'] = max(self.stats['peak_children'],len(live))
        if live:
            self.stats['max_sample_gap_seconds'] = max(self.stats['max_sample_gap_seconds'],now-self.last_sample)
        self.last_sample = now
        if rss > 4<<30:
            raise RuntimeError('RSS observed threshold')

    def collect(self, child, seconds=45, callback=None):
        end = min(self.deadline,time.monotonic()+seconds)
        while child.poll() is None:
            if time.monotonic()>=end:
                raise TimeoutError('child deadline')
            self.tick()
            if callback:
                callback()
        # Drain only remaining registered output for this reaped direct child.
        while any(k.data[0] is child for k in self.selector.get_map().values()):
            if time.monotonic()>=end:
                raise TimeoutError('output drain deadline')
            self.tick()
        out,err = self.logs[child.pid]
        if child.returncode:
            raise RuntimeError('child exit %s: %s' % (child.returncode,bytes(err[-4096:]).decode('utf-8','replace')))
        return bytes(out).decode()

    def stop(self, child, kill=False):
        if child.poll() is None:
            child.kill() if kill else child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=3)
        return child.returncode

    def close(self):
        errors=[]
        for child in reversed(self.children):
            try:
                self.stop(child)
            except Exception as exc:
                errors.append(str(exc))
        for key in list(self.selector.get_map().values()):
            self.selector.unregister(key.fileobj)
            key.fileobj.close()
        self.selector.close()
        if errors or any(p.poll() is None for p in self.children):
            raise RuntimeError('cleanup unproven: '+str(errors))

    def listeners(self, child):
        # Read-only host observation; never invokes a target CLI command.
        r = subprocess.run(['/usr/sbin/lsof','-nP','-a','-p',str(child.pid),'-iTCP','-sTCP:LISTEN','-Fn'],
                           capture_output=True,timeout=3,env={'PATH':'/usr/bin:/bin'})
        if r.returncode not in (0,1) or len(r.stdout)>16384:
            raise RuntimeError('listener observation failed')
        return sorted({line[1:] for line in r.stdout.decode().splitlines() if line.startswith('n')})
