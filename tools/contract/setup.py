#!/usr/bin/env python3
"""Local CT01 setup only. Standard library bootstrap; no resolver or build hooks."""
import base64
import csv
import email.parser
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import posixpath
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / 'artifacts'
VENV = ROOT / '.venv'
HOSTS = {'github.com', 'release-assets.githubusercontent.com', 'files.pythonhosted.org'}
MiB = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_name(name):
    require(name and '\\' not in name and '\x00' not in name, 'unsafe archive path')
    p = PurePosixPath(name.rstrip('/'))
    require(not p.is_absolute() and all(x not in ('', '.', '..') for x in name.rstrip('/').split('/')), 'unsafe archive component')
    return str(p)


def check_url(url):
    u = urllib.parse.urlsplit(url)
    require(u.scheme == 'https' and u.hostname in HOSTS and u.port in (None, 443)
            and not u.username and not u.password and not u.fragment, 'unapproved download URL')


class Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self):
        self.count = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.count += 1
        require(self.count <= 2, 'redirect limit')
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def expired(signum, frame):
    raise TimeoutError('artifact wall timeout')


def terminated(signum, frame):
    raise KeyboardInterrupt('setup terminated')


def child_environment(temp):
    # Do not copy loader, launcher, Python, proxy or credential variables.
    return {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C', 'TMPDIR': str(temp)}


def installer_command(python, installer, wheels):
    bootstrap = "import sys,runpy;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('installer',run_name='__main__')"
    return [str(python), '-I', '-B', '-c', bootstrap, str(installer),
            '--validate-record', 'all', '--no-compile-bytecode', *map(str, wheels)]


def acquire(item):
    path = ARTIFACTS / item['filename']
    require(path.parent == ARTIFACTS and not path.is_symlink(), 'unsafe artifact filename')
    if path.exists():
        require(path.stat().st_size == item['size'] and hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], 'existing artifact drift')
        return path
    proxy = {}
    try:
        with socket.create_connection(('127.0.0.1', 7890), timeout=1):
            proxy = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
    except OSError:
        pass
    check_url(item['url'])
    part = path.with_name(path.name + '.part')
    require(not part.exists() and not part.is_symlink(), 'partial path already exists')
    for attempt in range(2):
        owned = False
        previous_alarm = signal.getsignal(signal.SIGALRM)
        previous_term = signal.getsignal(signal.SIGTERM)
        previous_timer = signal.getitimer(signal.ITIMER_REAL)
        try:
            signal.signal(signal.SIGALRM, expired)
            signal.signal(signal.SIGTERM, terminated)
            signal.setitimer(signal.ITIMER_REAL, 180)
            opener = urllib.request.build_opener(urllib.request.ProxyHandler(proxy), Redirects())
            size, digest = 0, hashlib.sha256()
            with part.open('xb') as out:
                owned = True
                with opener.open(item['url'], timeout=30) as response:
                    check_url(response.url)
                    while True:
                        chunk = response.read(min(65536, item['size'] - size + 1))
                        if not chunk:
                            break
                        size += len(chunk)
                        require(size <= item['size'], 'download size overflow')
                        digest.update(chunk)
                        out.write(chunk)
            require(size == item['size'] and digest.hexdigest() == item['sha256'], 'artifact size/hash mismatch')
            part.rename(path)
            print('verified', item['filename'], flush=True)
            return path
        except BaseException as error:
            if owned:
                part.unlink(missing_ok=True)
            if not isinstance(error, Exception) or attempt == 1:
                raise
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous_alarm)
            signal.signal(signal.SIGTERM, previous_term)
            signal.setitimer(signal.ITIMER_REAL, *previous_timer)


def inspect_runtime(path):
    with tarfile.open(path, 'r:gz') as archive:
        members = []
        names, links = set(), {}
        total = 0
        for m in archive:
            require(len(members) < 10000, 'tar member limit')
            name = safe_name(m.name)
            require(name == 'python' or name.startswith('python/'), 'runtime root')
            require(name not in names, 'duplicate tar member')
            require(m.isdir() or m.isfile() or m.issym(), 'tar member type')
            require(not m.sparse and not (m.mode & 0o7000), 'tar sparse/special mode')
            require(0 <= m.size <= 64 * MiB, 'tar member size')
            total += m.size
            require(total <= 256 * MiB, 'tar expanded size')
            if m.issym():
                require(not m.linkname.startswith('/') and '\\' not in m.linkname and '\x00' not in m.linkname, 'tar link')
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), m.linkname))
                require(dest == 'python' or dest.startswith('python/'), 'escaping tar link')
                links[name] = dest
            names.add(name)
            members.append((name, m))
        for name in names:
            require(not any(str(p) in links for p in PurePosixPath(name).parents), 'member under symlink')
        for start in links:
            seen, current = set(), start
            while current in links:
                require(current not in seen, 'tar link cycle')
                seen.add(current)
                current = links[current]
            require(current in names and not any(str(p) in links for p in PurePosixPath(current).parents), 'unresolved tar link')
        require(any('LICENSE' in name for name in names), 'runtime notices missing')
        target = ARTIFACTS / 'runtime'
        target.mkdir(exist_ok=False)
        for name, m in members:
            dst = target / name
            if m.isdir():
                dst.mkdir(parents=True, exist_ok=True)
                dst.chmod(0o755)
            elif m.isfile():
                dst.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(m) as source, dst.open('xb') as out:
                    shutil.copyfileobj(source, out, length=65536)
                dst.chmod(0o600 | (m.mode & 0o155))
        for name, m in members:
            if m.issym():
                dst = target / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.symlink_to(m.linkname)
        return target / 'python/bin/python3'


def normal(name):
    return name.replace('_', '-').lower()


def inspect_wheel(path, item):
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        require(len(infos) <= 10000, 'wheel member count')
        require(sum(x.file_size for x in infos) <= 64 * MiB, 'wheel expanded size')
        files, names = {}, set()
        for i in infos:
            name = safe_name(i.filename)
            require(name not in names, 'duplicate wheel path')
            names.add(name)
            mode = i.external_attr >> 16
            require(not stat.S_ISLNK(mode) and stat.S_IFMT(mode) in (0, stat.S_IFREG, stat.S_IFDIR), 'wheel file type')
            require(not mode & 0o7000 and not i.flag_bits & 1, 'wheel mode/encryption')
            require(i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), 'wheel compression')
            require(i.file_size <= 16 * MiB, 'wheel member size')
            require(not name.endswith('.pth') and name.split('/')[-1] not in ('sitecustomize.py', 'usercustomize.py'), 'startup hook')
            require(not any(p.endswith('.data') for p in PurePosixPath(name).parts), 'wheel relocation')
            if not i.is_dir():
                files[name] = archive.read(i)
        dist = item['name'].replace('-', '_') + '-' + item['version'] + '.dist-info'
        require({n.split('/')[0] for n in files if '.dist-info/' in n} == {dist}, 'dist-info identity')
        metadata = email.parser.BytesParser().parsebytes(files[dist + '/METADATA'])
        require(normal(metadata['Name']) == normal(item['name']) and metadata['Version'] == item['version'], 'wheel identity')
        require(metadata['Requires-Python'] == item['requires_python'], 'wheel Python marker drift')
        require(sorted(metadata.get_all('Requires-Dist', [])) == sorted(item.get('wheel_requires_dist', item['requires_dist'])), 'wheel dependencies drift')
        require(any('licens' in n.lower() or 'copying' in n.lower() for n in files if n.startswith(dist + '/')), 'wheel license missing')
        record = dist + '/RECORD'
        rows = list(csv.reader(io.StringIO(files[record].decode('utf8'))))
        require(all(len(r) == 3 for r in rows), 'RECORD shape')
        require(len(rows) == len(files) and {r[0] for r in rows} == set(files), 'RECORD closure')
        for name, digest, size in rows:
            if name == record:
                require(not digest and not size, 'RECORD self reference')
                continue
            wanted = 'sha256=' + base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).rstrip(b'=').decode()
            require(digest == wanted and size == str(len(files[name])), 'RECORD content mismatch')
    return path


def main():
    download_only = '--download-artifacts-only' in sys.argv[1:]
    unknown_args = [a for a in sys.argv[1:] if a != '--download-artifacts-only']
    require(not unknown_args, f'unknown arguments: {unknown_args}')
    if not download_only:
        require(platform.system() == 'Darwin' and platform.machine() == 'arm64', 'only admitted Darwin arm64')
        require(not VENV.exists() and not VENV.is_symlink(), 'venv already exists')
    ARTIFACTS.mkdir(exist_ok=True)
    require(not ARTIFACTS.is_symlink(), 'artifact root symlink')
    data = json.loads((ROOT / 'requirements.lock').read_text())
    runtime = acquire(data['runtime'])
    wheels = [inspect_wheel(acquire(w), w) for w in data['wheels']]
    if download_only:
        print(json.dumps({
            'artifacts_dir': str(ARTIFACTS),
            'verified_artifact_count': 1 + len(wheels),
            'download_only': True,
        }, indent=2))
        return
    interpreter = inspect_runtime(runtime)
    with tempfile.TemporaryDirectory(prefix='setup-', dir=ARTIFACTS) as temp:
        env = child_environment(temp)
        subprocess.run([str(interpreter), '-I', '-B', '-m', 'venv', '--without-pip', str(VENV)], check=True, env=env)
        python = VENV / 'bin/python'
        installer = next(p for p in wheels if p.name.startswith('installer-'))
        subprocess.run(installer_command(python, installer, wheels), check=True, env=env)
        code = "import importlib.metadata as m,json,sys,ssl,sqlite3,pyexpat;print(json.dumps({'python':sys.version.split()[0],'packages':{d.metadata['Name']:d.version for d in m.distributions()},'openssl':ssl.OPENSSL_VERSION,'sqlite':sqlite3.sqlite_version,'expat':pyexpat.EXPAT_VERSION}))"
        result = subprocess.run([str(python), '-I', '-B', '-c', code], check=True, capture_output=True, text=True, env=env)
    observed = json.loads(result.stdout)
    require(observed['python'] == data['runtime']['version'], 'runtime version drift')
    require({normal(k): v for k, v in observed['packages'].items()} == {normal(w['name']): w['version'] for w in data['wheels']}, 'installed closure drift')
    for record in VENV.glob('lib/python*/site-packages/*.dist-info/RECORD'):
        for row in csv.reader(io.StringIO(record.read_text())):
            target = (record.parent.parent / row[0]).resolve()
            require(os.path.commonpath([str(target), str(VENV)]) == str(VENV), 'installed path escaped venv')
    print(json.dumps(observed, indent=2))
    print('CT01 tool environment ready; no candidate validation performed.')


if __name__ == '__main__':
    main()
