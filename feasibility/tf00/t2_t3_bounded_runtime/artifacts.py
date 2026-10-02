"""Exact, no-installer materialization of previously inspected publisher bytes."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tarfile
import time
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[3]
RECOVERY = ROOT / 'feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md'
RECOVERY_SHA = '707db05871f3d96bb60f3efb2a367ada484ffe1199a876ce6d990db31a4f50c7'
MAX_TOTAL = 82521441
MAX_EXPANDED = 300 << 20


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def evidence():
    if sha(RECOVERY) != RECOVERY_SHA:
        raise ValueError('recovery evidence drift')
    text = RECOVERY.read_text()
    return json.loads(text.split('```json\n')[1].split('\n```')[0])


def safe_path(name):
    path = PurePosixPath(name)
    if not name or name.startswith('/') or '\\' in name or '\x00' in name:
        raise ValueError('unsafe member')
    if any(p in ('', '.', '..') for p in name.rstrip('/').split('/')):
        raise ValueError('noncanonical member')
    return path


def safe_destination(root, name):
    rel = safe_path(name)
    dest = root.joinpath(*rel.parts)
    parent = dest.parent
    while parent != root:
        if parent.is_symlink():
            raise ValueError('link ancestor')
        parent = parent.parent
    if dest.is_symlink() or dest.exists():
        raise ValueError('overlapping member')
    return dest


def verify_tree(root, expected):
    files = {p.relative_to(root).as_posix(): p for p in root.rglob('*') if p.is_file() or p.is_symlink()}
    wanted = {e['path']: e for e in expected if e['kind'] != 'directory'}
    if set(files) != set(wanted):
        raise ValueError('tree membership drift')
    for name, e in wanted.items():
        p = files[name]
        if e['kind'] == 'symlink':
            if not p.is_symlink() or os.readlink(p) != e['target'] or not p.resolve().is_file():
                raise ValueError('link drift')
            if root not in p.resolve().parents:
                raise ValueError('escaping link')
        elif p.is_symlink() or p.stat().st_size != e['bytes'] or sha(p) != e['sha256']:
            raise ValueError('member drift: ' + name)
    return len(wanted)


def materialize(archive, root, expected):
    """No extractall. Validate every member before selecting files and links."""
    records = {e['path']: e for e in expected}
    if len(records) != len(expected):
        raise ValueError('duplicate expected path')
    for name in records:
        safe_path(name)
    seen, links, expanded = set(), [], 0
    root.mkdir(mode=0o700)

    def consume(name, kind, stream=None, target=None, size=0):
        nonlocal expanded
        name = str(safe_path(name))
        if name in seen:
            raise ValueError('duplicate member')
        seen.add(name)
        e = records.get(name)
        if kind == 'directory':
            # Tar directory metadata is not in the accepted install-only manifest.
            if e and e['kind'] != 'directory':
                raise ValueError('directory type mismatch')
            if not any(k.startswith(name + '/') for k in records):
                raise ValueError('unexpected directory')
            return
        if e is None or e['kind'] != kind:
            raise ValueError('unexpected member/type')
        if kind == 'symlink':
            if target != e['target'] or target.startswith('/') or '\\' in target:
                raise ValueError('link mismatch')
            # Resolve lexically under root after regular files have been written.
            dest = safe_destination(root, name)
            resolved = (dest.parent / target).resolve()
            if root not in resolved.parents:
                raise ValueError('link escape')
            links.append((dest, target, resolved))
            return
        if kind != 'regular' or size != e['bytes']:
            raise ValueError('size/type mismatch')
        expanded += size
        if expanded > MAX_EXPANDED:
            raise ValueError('expanded cap')
        dest = safe_destination(root, name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        h, count = hashlib.sha256(), 0
        with dest.open('xb') as out:
            while True:
                b = stream.read(min(1 << 20, size - count + 1))
                if not b:
                    break
                count += len(b)
                if count > size:
                    raise ValueError('member overflow')
                h.update(b)
                out.write(b)
        if count != size or h.hexdigest() != e['sha256']:
            raise ValueError('member digest mismatch')
        dest.chmod(0o444)

    if archive.name.endswith('.whl'):
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                mode = info.external_attr >> 16
                if stat.S_ISLNK(mode) or info.flag_bits & 1:
                    raise ValueError('wheel link/encryption')
                if info.is_dir():
                    consume(info.filename.rstrip('/'), 'directory')
                else:
                    with z.open(info) as f:
                        consume(info.filename, 'regular', f, size=info.file_size)
    else:
        with tarfile.open(archive, 'r:gz') as t:
            for info in t:
                if info.isdir():
                    consume(info.name.rstrip('/'), 'directory')
                elif info.issym():
                    consume(info.name, 'symlink', target=info.linkname)
                elif info.isfile():
                    with t.extractfile(info) as f:
                        consume(info.name, 'regular', f, size=info.size)
                else:
                    raise ValueError('special archive member')
    required = {k for k,v in records.items() if v['kind'] != 'directory'}
    if not required <= seen:
        raise ValueError('missing archive member')
    for dest, target, resolved in links:
        if not resolved.is_file():
            raise ValueError('unresolved link')
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(target)
    verify_tree(root, expected)


class Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, initial):
        self.initial = urllib.parse.urlsplit(initial).hostname
        self.hops = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.hops += 1
        p = urllib.parse.urlsplit(newurl)
        if (self.initial != 'github.com' or self.hops > 3 or p.scheme != 'https'
                or p.hostname != 'release-assets.githubusercontent.com'
                or p.username or p.password or p.port not in (None, 443) or p.fragment):
            raise ValueError('redirect refused')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(item, scratch, log):
    url = item['url']
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in ('github.com','files.pythonhosted.org'):
        raise ValueError('artifact URL')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), Redirects(url))
    dest = scratch / item['name']
    claim = {'name': item['name'], 'bytes': 0, 'state': 'claimed'}
    log.append(claim)
    start = time.monotonic()
    h = hashlib.sha256()
    request = urllib.request.Request(url, headers={'User-Agent': 'Veronica-TF00-bounded-research', 'Accept-Encoding': 'identity'})
    with opener.open(request, timeout=15) as response, dest.open('xb') as out:
        if response.status != 200:
            raise ValueError('artifact status')
        while True:
            if time.monotonic() - start > 180:
                raise TimeoutError('artifact deadline')
            block = response.read(min(1 << 20, item['size'] - claim['bytes'] + 1))
            if not block:
                break
            claim['bytes'] += len(block)
            if claim['bytes'] > item['size'] or sum(x['bytes'] for x in log) > MAX_TOTAL:
                raise ValueError('transfer cap')
            h.update(block)
            out.write(block)
    if claim['bytes'] != item['size'] or h.hexdigest() != item['sha256']:
        raise ValueError('artifact digest/size')
    claim.update(state='verified', sha256=h.hexdigest())
    return dest


def runtime_member(index, entry):
    """Deterministic subset; retained originals/notices are never target-readable."""
    if entry['kind'] != 'regular':
        return False
    path = entry['path']
    if index != 0:
        return True
    if path in ('python/bin/python3.12', 'python/lib/libpython3.12.dylib'):
        return True
    prefix = 'python/lib/python3.12/'
    if not path.startswith(prefix):
        return False
    relative = path[len(prefix):]
    if relative.split('/')[0] in ('site-packages','ensurepip','idlelib','tkinter','turtledemo'):
        return False
    if relative.startswith(('config-','lib-dynload/_tkinter')):
        return False
    return True


def project_runtime(source, dest, index, scan):
    """Copy only reviewed selected members; no target is run during projection."""
    import shutil
    selected = [e for e in scan['manifest'] if runtime_member(index,e)]
    dest.mkdir(mode=0o700)
    for entry in selected:
        target = dest / entry['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source/entry['path'], target)
        target.chmod(0o444)
    verify_tree(dest, selected)
    native = [dest/m['path'] for m in scan['macho'] if runtime_member(index,dict(m,kind='regular'))]
    for m in scan['macho']:
        if runtime_member(index,dict(m,kind='regular')) and sha(dest/m['path']) != m['sha256']:
            raise ValueError('native projection drift')
    return selected, native
