"""Explicit bounded download and static inspection; never execute the acquired Collector."""
import argparse
import base64
import hashlib
import gzip
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import signal
import struct
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
BASE=HERE.parents[1]
sys.path.insert(0,str(BASE/'t2_t3_bounded_runtime'))
import terminal

NAME='otelcol-otlp_0.162.0_darwin_arm64.tar.gz'
URL='https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.162.0/'+NAME
SIZE=11382048
SHA='71075a935b43ea57b7f952609d60e09976faeb75c88b4057470769381f6aa852'
HOSTS={'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}


def allowed(url):
    p=urllib.parse.urlsplit(url)
    if p.scheme!='https' or p.hostname not in HOSTS or p.port not in (None,443) or p.username or p.password:
        raise ValueError('redirect outside release origin/CDN')


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        allowed(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def candidate_digest():
    h=hashlib.sha256()
    for path in sorted([HERE/'acquire.py',HERE/'INPUTS.json',*HERE.glob('tests/test_acquire.py')]):
        h.update(path.relative_to(HERE).as_posix().encode()+b'\0'+path.read_bytes()+b'\0')
    return h.hexdigest()


def preflight():
    if sys.version_info[:3]!=(3,9,6):raise ValueError('host Python drift')
    for path,sha in json.loads((HERE/'INPUTS.json').read_text()).items():
        if hashlib.sha256((BASE.parents[1]/path).read_bytes()).hexdigest()!=sha:raise ValueError('input drift: '+path)
    asset=next(x for x in json.loads((PARENT/'otel-release.json').read_text())['assets'] if x['name']==NAME)
    if asset['size']!=SIZE or asset['digest']!='sha256:'+SHA or asset['browser_download_url']!=URL:raise ValueError('release mismatch')
    if (PARENT/'otel.sha256').read_text().strip()!=SHA:raise ValueError('checksum mismatch')
    bundle=json.loads((PARENT/'otel.sigstore.json').read_text())
    if base64.b64decode(bundle['messageSignature']['messageDigest']['digest']).hex()!=SHA:raise ValueError('bundle subject mismatch')


def inspect_archive(data,destination):
    if len(data)!=SIZE or hashlib.sha256(data).hexdigest()!=SHA:raise ValueError('archive integrity')
    entries=[];total=0;names=set()
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:expanded=stream.read((65<<20)+1)
    if len(expanded)>65<<20:raise ValueError('expanded archive cap')
    with tarfile.open(fileobj=io.BytesIO(expanded),mode='r:') as archive:
        for member in archive:
            name=member.name;p=PurePosixPath(name)
            if len(entries)>=16 or p.is_absolute() or '..' in p.parts or name in names or not member.isfile():
                raise ValueError('unsafe archive member')
            if name not in {'otelcol-otlp','LICENSE','README.md'} or member.size>64<<20 or member.size<0:
                raise ValueError('unexpected member or size')
            names.add(name);total+=member.size
            if total>65<<20:raise ValueError('expanded byte cap')
            source=archive.extractfile(member);content=source.read(member.size+1)
            if len(content)!=member.size:raise ValueError('member short read')
            if name=='otelcol-otlp':
                if len(content)<8 or struct.unpack('<II',content[:8])!=(0xfeedfacf,0x100000c):raise ValueError('not arm64 Mach-O')
            target=destination/name
            with target.open('xb') as f:f.write(content)
            target.chmod(0o400) # inert until separately reviewed runtime changes this exact task-owned file
            entries.append(dict(name=name,bytes=len(content),sha256=hashlib.sha256(content).hexdigest()))
    if 'otelcol-otlp' not in names:raise ValueError('required distribution binary missing')
    return entries


def download():
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),Redirect())
    end=time.monotonic()+90;data=bytearray();allowed(URL)
    with opener.open(urllib.request.Request(URL,headers={'User-Agent':'Veronica-T7-static-acquisition'}),timeout=5) as response:
        allowed(response.url)
        while True:
            if time.monotonic()>end:raise TimeoutError('aggregate download deadline')
            block=response.read(min(65536,SIZE+1-len(data)))
            if time.monotonic()>end:raise TimeoutError('aggregate download deadline after read')
            if not block:break
            data.extend(block)
            if len(data)>SIZE:raise ValueError('archive byte cap')
    return data


class TerminalTimeout(BaseException):
    pass


def terminal_timeout(signum,frame):
    raise TerminalTimeout('terminal budget exhausted; recover owned residue/pending records manually')


def static_stage(data,root,record):
    record['members']=inspect_archive(data,root)
    record['archive_sha256']=hashlib.sha256(data).hexdigest();record['archive_bytes']=len(data)
    (root/NAME).write_bytes(data);(root/NAME).chmod(0o400)
    license_path=root/'LICENSE'
    if not license_path.exists():
        license_path.write_bytes((PARENT/'metadata/otel-license.txt').read_bytes());license_path.chmod(0o400)
    record['retained_license_sha256']=hashlib.sha256(license_path.read_bytes()).hexdigest()
    record['qualified']=True


def execute(reviewed,attempt=None):
    preflight()
    if reviewed!=candidate_digest():raise ValueError('reviewed digest mismatch')
    if shutil.disk_usage(BASE).free<1<<30:raise RuntimeError('at least 1 GiB free required before acquisition START')
    if attempt not in (None,'binary-only'):raise ValueError('unknown acquisition attempt')
    output=HERE
    predecessor_digest=None
    if attempt:
        prior=json.loads((HERE/'ACQUIRE_RESULT.json').read_text())
        if prior['qualified'] or prior.get('cleanup') is not True or prior['errors']!=['ValueError: required distribution members missing']:
            raise ValueError('unexpected acquisition predecessor')
        predecessor_digest=hashlib.sha256((HERE/'ACQUIRE_RESULT.json').read_bytes()).hexdigest()
        parent=HERE/'attempts'
        if parent.is_symlink():raise ValueError('attempt parent symlink')
        parent.mkdir(exist_ok=True);output=parent/attempt;output.mkdir()
    terminal.exclusive_json(output/'ACQUIRE_START.json',{'candidate_digest':reviewed,'attempt':attempt,'predecessor_result_sha256':predecessor_digest})
    record={'candidate_digest':reviewed,'executed_target':False,'errors':[],'qualified':False};root=None
    with terminal.Signals() as sig:
        try:
            signal.setitimer(signal.ITIMER_REAL,120)
            root=Path(tempfile.mkdtemp(prefix='.tf00-remaining-otel-',dir=BASE)).resolve();record['owned_root']=str(root)
            data=download()
            static_stage(data,root,record)
        except BaseException as exc:
            record['qualified']=False
            record['errors'].append(type(exc).__name__+': '+str(exc))
        finally:sig.finalizing()
        # Dedicated terminal budget; timeout leaves exclusive pending/raw bytes for recovery.
        signal.signal(signal.SIGALRM,terminal_timeout);signal.setitimer(signal.ITIMER_REAL,20)
        if record['errors']:
            try:
                if root:shutil.rmtree(root)
                record['cleanup']=True
            except TerminalTimeout:raise
            except BaseException as exc:record['errors'].append('cleanup: '+str(exc));record['cleanup']=False
        record['retained_inert_for_review']=bool(not record['errors'] and root and root.exists() and record['qualified'])
        record['qualified']=record['retained_inert_for_review']
        terminal.exclusive_json(output/'ACQUIRE_RESULT.json',record)
    return 0 if record['qualified'] and not record['errors'] else 2


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--reviewed-digest');p.add_argument('--attempt',choices=['binary-only']);a=p.parse_args()
    if a.execute:raise SystemExit(execute(a.reviewed_digest,a.attempt))
    preflight();print(json.dumps({'candidate_digest':candidate_digest(),'executed_target':False,'acquired':False}))
