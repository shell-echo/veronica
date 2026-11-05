"""One fixed module's hash transcripts and two checkpoint signatures; not a log client."""
import argparse
import base64
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CHECKS = ROOT / 'plans/contract_foundation/.checks'
TUF = ROOT / 'tools/tuf_probe'
LOCK_SHA = '2df2c7b1aed1ac3d8881af4b8613d87513ef3e5bd984d6e699fdb487333c7633'
KEY = 'sum.golang.org+033de0ae+Ac4zctda0e5eza+HJyk9SxEdh+s3Ux18htTTAD8OuAn8'
MODULE = 'github.com/golang/snappy'
VERSION = 'v1.0.0'
PREFIX = MODULE + '@' + VERSION + '/'
ZIP_SHA = 'd712fef567e361d17e879f80ea53ebfdf529185a6bc74a2aa1996133ddd0a930'
MOD_SHA = 'f56debc9765b8492979fefa31209b67c9627d90e2469c6159c940daf6d249905'
LOOKUP_SHA = 'b41f07b132957d13bea0899ff53de81acb464156eb5bae794b3303e1609cbe04'
LATEST_SHA = 'f5ff235d76c33447ad992e583abffd556707f72857b606fb344b6e26a1348677'
_public_class = None
_invalid_signature = None
_backend = None


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def no_links(path, base):
    path, base = Path(path).absolute(), Path(base).absolute()
    require('..' not in path.parts, 'parent traversal in selected path')
    require(path == base or base in path.parents, 'path outside selected boundary')
    for p in [path, *path.parents]:
        require(not p.is_symlink(), 'symbolic link in selected path')
        if p == base:
            break
    return path


def read_input(path, limit):
    p = no_links(path, CHECKS)
    require(p.is_file() and p.stat().st_size <= limit, 'input file/length boundary')
    with p.open('rb') as f:
        raw = f.read(limit + 1)
    require(len(raw) <= limit, 'input grew beyond boundary')
    return raw


def check_environment():
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
            'use reviewed Python with -I -S -B')
    require(sys.version_info[:3] == (3, 13, 16), 'reviewed Python version required')
    expected = (ROOT / 'tools/contract/.venv/bin/python3').resolve()
    require(Path(sys.executable).resolve() == expected, 'reviewed existing interpreter required')
    allowed = {'PATH', 'LC_ALL', 'LANG', 'LC_CTYPE', 'TMPDIR', '__CF_USER_TEXT_ENCODING'}
    require(set(os.environ) <= allowed and os.environ.get('PATH') == '/usr/bin:/bin'
            and os.environ.get('LC_ALL') == 'C', 'unapproved process environment')
    temp = no_links(os.environ.get('TMPDIR', ''), CHECKS)
    require(temp.is_dir(), 'owned temporary directory required')
    cache = no_links(sys.pycache_prefix or '', temp)
    require(cache == temp / 'pycache' and cache.is_dir() and not any(cache.iterdir()),
            'empty owned pycache prefix required to bypass old caches')
    cf = os.environ.get('__CF_USER_TEXT_ENCODING')
    if cf is not None:
        require(re.fullmatch(r'0x[0-9A-Fa-f]+:0x[0-9A-Fa-f]+:0x[0-9A-Fa-f]+', cf)
                and int(cf.split(':')[0], 16) == os.getuid(), 'unexpected system encoding')


def inspect_runtime():
    """Parent uses existing system Python; compare installed runtime to original archive."""
    contract = ROOT / 'tools/contract'
    lock_path = no_links(contract / 'requirements.lock', contract)
    require(lock_path.stat().st_size <= 1048576 and sha(lock_path.read_bytes()) ==
            '2e1b18cbfcfaa0aadfb2850db4d1879db7af9ab500a8d7af7e4c5c6dab41e166', 'runtime parent lock drift')
    item = json.loads(lock_path.read_text())['runtime']
    require(item['version'] == '3.13.16' and item['size'] == 25374794 and item['sha256'] ==
            'ca8aa2715d2c89a213b6fbf85f76ae0be7e8e8796f9c61f770d8154caf53bcec', 'runtime pin drift')
    archive = no_links(contract / 'artifacts' / item['filename'], contract)
    require(archive.is_file() and archive.stat().st_size == item['size'], 'runtime archive size')
    raw = archive.read_bytes()
    require(sha(raw) == item['sha256'], 'runtime archive drift')
    base = no_links(contract / 'artifacts/runtime', contract)
    names, directories, ledger, links, archived_cache = set(), set(), [], 0, []
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as source:
        for number, member in enumerate(source, 1):
            name = member.name
            require(number <= 10000 and name.startswith('python/') and
                    not any(x in {'', '.', '..'} for x in name.split('/')) and
                    name not in names and (member.isfile() or member.issym()) and
                    0 <= member.size <= 67108864, 'fixed runtime member policy')
            names.add(name)
            path = base / name
            directories.update(p.relative_to(base).as_posix() for p in path.parents if base in p.parents)
            no_links(path.parent, base)
            if member.issym():
                require(path.is_symlink() and os.readlink(path) == member.linkname,
                        'runtime link drift')
                links += 1
            elif name.endswith('.pyc'):
                no_links(path, base)
                require(path.is_file() and '/__pycache__/' in name, 'runtime cache type drift')
                archived_cache.append({'name': name, 'actual_size': path.stat().st_size,
                                       'archive_size': member.size, 'trusted_for_execution': False})
            else:
                no_links(path, base)
                require(path.is_file() and path.stat().st_size == member.size and
                        stat.S_IMODE(path.stat().st_mode) == (0o600 | (member.mode & 0o155)),
                        'runtime installed type/size/mode drift')
                expected = hashlib.sha256(source.extractfile(member).read()).hexdigest()
                require(sha(path.read_bytes()) == expected, 'runtime installed content drift')
                ledger.append((name, member.size, expected))
    require(len(ledger) == 1643 and links == 9 and len(archived_cache) == 3
            and sum(x[1] for x in ledger) == 65531741,
            'runtime fixed closure')
    ignored_pyc = 0
    for number, path in enumerate(base.rglob('*'), 1):
        require(number <= 10000, 'runtime installed entry limit')
        name = path.relative_to(base).as_posix()
        if name in names:
            continue
        if path.is_dir() and not path.is_symlink():
            require(name in directories or path.name == '__pycache__', 'unexpected runtime directory')
            continue
        # Old generated caches are retained; the reviewed launch redirects all cache reads.
        require(path.is_file() and not path.is_symlink() and path.parent.name == '__pycache__'
                and path.name.endswith('.cpython-313.pyc') and
                (path.parent.parent / (path.name[:-len('.cpython-313.pyc')] + '.py')).relative_to(base).as_posix()
                in names, 'unexpected runtime payload')
        ignored_pyc += 1
    venv = no_links(contract / '.venv/bin', contract)
    launcher = venv / 'python3'
    expected_link = base / 'python/bin/python3'
    require(launcher.is_symlink() and os.readlink(launcher) == str(expected_link)
            and launcher.resolve() == base / 'python/bin/python3.13', 'runtime launcher drift')
    config = no_links(contract / '.venv/pyvenv.cfg', contract)
    expected_cfg = ('home = ' + str(base / 'python/bin') + '\ninclude-system-site-packages = false\n'
                    'version = 3.13.16\nexecutable = ' + str(base / 'python/bin/python3.13') + '\n'
                    'command = ' + str(expected_link) + ' -m venv --without-pip ' + str(contract / '.venv') + '\n')
    require(config.stat().st_size <= 4096 and config.read_text() == expected_cfg, 'runtime venv configuration drift')
    return {'archive_sha256': item['sha256'], 'regular_files_equal_archive': len(ledger),
            'links_equal_archive': links, 'regular_bytes': sum(x[1] for x in ledger),
            'payload_digest': sha(json.dumps(sorted(ledger), separators=(',', ':')).encode()),
            'extra_pyc_retained_not_trusted': ignored_pyc, 'archive_pyc_not_trusted': archived_cache,
            'launcher_and_config_verified': True}


def inspect_backend():
    """Standard-library inspection only; no package import or restoration."""
    lock_path = no_links(TUF / 'requirements.lock', TUF)
    require(lock_path.is_file() and lock_path.stat().st_size <= 65536, 'reused lock size')
    raw = lock_path.read_bytes()
    require(sha(raw) == LOCK_SHA, 'reused lock drift')
    lock = json.loads(raw)
    for name, expected in [('requirements.lock', lock['reused_lock_sha256']),
                           ('setup.py', lock['reused_setup_sha256'])]:
        parent = no_links(ROOT / 'tools/contract' / name, ROOT / 'tools/contract')
        require(parent.is_file() and parent.stat().st_size <= 1048576
                and sha(parent.read_bytes()) == expected, 'parent runtime input drift')
    site = no_links(TUF / '.venv/lib/python3.13/site-packages', TUF)
    venv = TUF / '.venv'
    wanted_versions = {'tuf': '7.0.1', 'securesystemslib': '1.6.0', 'urllib3': '2.8.0',
                       'cryptography': '50.0.2', 'cffi': '2.1.1', 'pycparser': '3.12'}
    require({w['name']: w['version'] for w in lock['wheels']} == wanted_versions,
            'reused six-package closure drift')
    original_names, installed_names, ledger = set(), set(), []
    for w in lock['wheels']:
        archive = no_links(TUF / 'artifacts' / w['filename'], TUF)
        require(archive.is_file() and archive.stat().st_size == w['size'], 'reused wheel size drift')
        data = archive.read_bytes()
        require(len(data) == w['size'] and sha(data) == w['sha256'], 'reused wheel drift')
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            files = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
        require(len(files) == len([n for n in z.namelist() if not n.endswith('/')]),
                'duplicate wheel path')
        records = [n for n in files if n.endswith('.dist-info/RECORD')]
        require(len(records) == 1, 'wheel RECORD shape')
        record = records[0]
        for name, content in files.items():
            require(not name.endswith('.pth') and '.data/' not in name
                    and name not in {'sitecustomize.py', 'usercustomize.py'}, 'startup/relocation hook')
            p = no_links(site / name, venv)
            require(p.is_file(), 'installed payload missing')
            original_names.add(name)
            require(p.stat().st_size == len(content) if name != record else p.stat().st_size <= 65536,
                    'installed payload size drift')
            if name != record:
                require(p.read_bytes() == content, 'installed payload differs from wheel')
            ledger.append((name, sha(p.read_bytes())))
        require((site / record).stat().st_size <= 65536, 'installed RECORD size')
        rows = list(csv.reader(io.StringIO((site / record).read_text())))
        require(all(len(r) == 3 for r in rows), 'installed RECORD shape')
        require(len({r[0] for r in rows}) == len(rows), 'duplicate installed RECORD row')
        for name, digest, size in rows:
            target = (site / name).absolute()
            resolved = target.resolve()
            require(venv.resolve() in resolved.parents and not target.is_symlink(), 'installed path escape')
            if name not in files:
                require(w['name'] == 'cffi' and name == '../../../bin/cffi-gen-src',
                        'unexpected generated installed payload')
                no_links(venv / 'bin/cffi-gen-src', venv)
            if name == record:
                require(not digest and not size, 'RECORD self reference')
            else:
                require(size.isdecimal() and int(size) <= 16777216
                        and resolved.is_file() and resolved.stat().st_size == int(size),
                        'installed RECORD payload size')
                no_links(resolved, venv.resolve())
                content = resolved.read_bytes()
                require(digest == 'sha256=' + base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip('=')
                        and size == str(len(content)), 'installed RECORD payload drift')
            if '..' not in name.split('/'):
                installed_names.add(name)
    actual = set()
    for number, p in enumerate(site.rglob('*'), 1):
        require(number <= 4096, 'site-package entry boundary')
        require(not p.is_symlink(), 'site package link')
        if p.is_file():
            actual.add(p.relative_to(site).as_posix())
    require(actual == original_names == installed_names, 'unreviewed site-package content')
    notice = lock['associated_notices']
    for p in [TUF / notice['filename'], venv / notice['filename']]:
        no_links(p, TUF)
        require(p.stat().st_size == notice['size'] and sha(p.read_bytes()) == notice['sha256'],
                'reused companion notices drift')
    return {'versions': wanted_versions, 'installed_files': len(actual),
            'payload_digest': sha(json.dumps(sorted(ledger), separators=(',', ':')).encode()),
            'site': str(site), 'lock_sha256': LOCK_SHA, 'notices_sha256': notice['sha256'],
            'restored': False, 'external_packages_imported_by_inspection': 0}


def _load_verifier():
    global _public_class, _invalid_signature, _backend
    if _public_class is None:
        check_environment()
        _backend = inspect_backend()
        sys.path.insert(0, _backend['site'])
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        _public_class, _invalid_signature = Ed25519PublicKey, InvalidSignature
        _backend['crypto_public_api_loaded'] = True
    return _public_class


def _verify_raw(public, signature, message):
    require(len(public) == 32 and len(signature) == 64, 'Ed25519 byte lengths')
    cls = _load_verifier()
    try:
        cls.from_public_bytes(public).verify(signature, message)
    except _invalid_signature:
        raise ValueError('checkpoint signature invalid') from None


def _summary(entries):
    """Finite Hash1 normalization adapter, not a directory/module client."""
    names = [n for n, _ in entries]
    require(len(names) == len(set(names)) and all('\n' not in n and '\r' not in n for n in names),
            'ambiguous transcript name')
    transcript = b''.join(sha(content).encode() + b'  ' + name.encode() + b'\n'
                          for name, content in sorted(entries, key=lambda e: e[0].encode()))
    return 'h1:' + base64.b64encode(hashlib.sha256(transcript).digest()).decode(), transcript


def _zip_summary(data):
    require(len(data) <= 8388608, 'ZIP input boundary')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos = z.infolist()
        require(len(infos) == 23 and sum(i.file_size for i in infos) == 212025, 'fixed ZIP member boundary')
        entries = []
        for i in infos:
            rel = i.filename.removeprefix(PREFIX)
            require(i.orig_filename == i.filename and i.filename.startswith(PREFIX) and rel
                    and not any(p in {'', '.', '..'} for p in rel.split('/')) and '\\' not in rel
                    and stat.S_IFMT(i.external_attr >> 16) in {0, stat.S_IFREG}
                    and not i.flag_bits & 1 and i.compress_type in {0, 8}
                    and i.file_size <= 16777216, 'fixed ZIP member policy')
            entries.append((i.filename, z.read(i)))
    return _summary(entries)


def _b64(raw, size):
    try:
        value = base64.b64decode(raw, validate=True)
    except (ValueError, base64.binascii.Error):
        raise ValueError('invalid canonical base64') from None
    require(len(value) == size and base64.b64encode(value) == raw, 'base64 byte boundary')
    return value


def parse_checkpoint(data):
    require(len(data) <= 65536 and data.count(b'\n\n') == 1, 'checkpoint envelope boundary')
    body, signatures = data.split(b'\n\n')
    lines = body.split(b'\n')
    require(len(lines) == 3 and lines[0] == b'go.sum database tree'
            and re.fullmatch(rb'(0|[1-9][0-9]{0,11})', lines[1]), 'checkpoint tree text')
    root = _b64(lines[2], 32)
    prefix = '\u2014 sum.golang.org '.encode()
    require(signatures.startswith(prefix) and signatures.endswith(b'\n')
            and signatures.count(b'\n') == 1, 'single selected signature required')
    encoded = signatures[len(prefix):-1]
    signature = _b64(encoded, 68)
    name, key_hash, key_text = KEY.split('+', 2)
    key = _b64(key_text.encode(), 33)
    require(key[0] == 1 and hashlib.sha256(name.encode() + b'\n' + key).digest()[:4].hex() == key_hash,
            'selected verifier key identity')
    require(signature[:4].hex() == key_hash, 'unapproved signature key hash')
    return {'text': body + b'\n', 'signature': signature[4:], 'public': key[1:],
            'size': int(lines[1]), 'root': base64.b64encode(root).decode()}


def verify_checkpoint(data):
    parsed = parse_checkpoint(data)
    _verify_raw(parsed['public'], parsed['signature'], parsed['text'])
    return {'tree_size': parsed['size'], 'root_hash': parsed['root'],
            'text_sha256': sha(parsed['text']), 'checkpoint_signature_verified': True,
            'selected_verifier': KEY, 'inclusion_verified': False,
            'consistency_verified': False, 'current_or_publisher_authorized': False}


def parse_lookup(data):
    require(len(data) <= 65536, 'lookup boundary')
    marker = b'go.sum database tree\n'
    require(data.count(marker) == 1, 'lookup checkpoint boundary')
    prefix, note = data.split(marker, 1)
    require(prefix.endswith(b'\n\n'), 'lookup record separator')
    fields = prefix[:-2].split(b'\n')
    require(len(fields) == 3 and re.fullmatch(rb'(0|[1-9][0-9]{0,11})', fields[0]), 'lookup record shape')
    hashes = []
    for line, suffix in zip(fields[1:], ['', '/go.mod']):
        start = (MODULE + ' ' + VERSION + suffix + ' h1:').encode()
        require(line.startswith(start), 'fixed lookup module/version')
        _b64(line[len(start):], 32)
        hashes.append('h1:' + line[len(start):].decode())
    return int(fields[0]), hashes, marker + note


def fixed_note_inputs(lookup, latest):
    require(len(lookup) == 365 and sha(lookup) == LOOKUP_SHA, 'fixed lookup drift')
    require(len(latest) == 188 and sha(latest) == LATEST_SHA, 'fixed latest drift')


def observe(zip_bytes, mod_bytes, lookup_bytes, latest_bytes):
    require(len(zip_bytes) == 79639 and sha(zip_bytes) == ZIP_SHA, 'fixed ZIP drift')
    require(len(mod_bytes) == 32 and sha(mod_bytes) == MOD_SHA, 'fixed mod drift')
    zip_h1, zip_text = _zip_summary(zip_bytes)
    mod_h1, mod_text = _summary([('go.mod', mod_bytes)])
    record, expected, lookup_note = parse_lookup(lookup_bytes)
    require([zip_h1, mod_h1] == expected, 'h1 differs from untrusted record')
    older, latest = verify_checkpoint(lookup_note), verify_checkpoint(latest_bytes)
    require(record < older['tree_size'] <= latest['tree_size'], 'record/count ordering boundary')
    result = {'module': MODULE, 'version': VERSION, 'zip_sha256': ZIP_SHA, 'mod_sha256': MOD_SHA,
              'computed_zip_h1': zip_h1, 'computed_mod_h1': mod_h1,
              'lookup_raw_sha256': sha(lookup_bytes), 'latest_raw_sha256': sha(latest_bytes),
              'h1_matches_untrusted_lookup': True, 'lookup_record_number': record,
              'lookup_checkpoint': older, 'latest_checkpoint': latest,
              'record_authenticated': False, 'log_inclusion_verified': False,
              'log_consistency_verified': False, 'publisher_authorized': False,
              'current_verified': False, 'Go_or_Snappy_execution_admitted': False,
              'backend': _backend}
    return result, zip_text, mod_text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspect-backend', action='store_true')
    parser.add_argument('--zip', type=Path)
    parser.add_argument('--mod', type=Path)
    parser.add_argument('--lookup', type=Path)
    parser.add_argument('--latest', type=Path)
    parser.add_argument('--work-dir', type=Path)
    args = parser.parse_args()
    if args.inspect_backend:
        print(json.dumps(inspect_backend()))
        return
    check_environment()
    require(all([args.zip, args.mod, args.lookup, args.latest, args.work_dir]), 'all fixed inputs required')
    work = no_links(args.work_dir, CHECKS)
    require(not work.exists(), 'new owned output directory required')
    values = [read_input(p, cap) for p, cap in [(args.zip, 8388608), (args.mod, 4096),
                                              (args.lookup, 65536), (args.latest, 65536)]]
    fixed_note_inputs(values[2], values[3])
    work.mkdir(mode=0o700)
    result, zip_text, mod_text = observe(*values)
    (work / 'zip-summary.txt').write_bytes(zip_text)
    (work / 'mod-summary.txt').write_bytes(mod_text)
    (work / 'observation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
