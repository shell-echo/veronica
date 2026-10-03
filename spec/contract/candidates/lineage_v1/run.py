#!/usr/bin/env python3
"""CT02 offline bootstrap: verify installed bytes before isolated dependency import."""
import sys
if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use trusted host Python -I -S -B for CT02 bootstrap')
import argparse
import base64
import configparser
import csv
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import stat
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
LOCK_SHA = '2e1b18cbfcfaa0aadfb2850db4d1879db7af9ab500a8d7af7e4c5c6dab41e166'


def require(condition, message):
    if not condition:
        raise ValueError('CT02 bootstrap: ' + message)


def unlinked(path):
    path = Path(os.path.abspath(path))
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'symlink in input path')
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_bytes(path, maximum):
    require(stat.S_ISREG(path.lstat().st_mode), 'not a regular file')
    with path.open('rb') as source:
        data = source.read(maximum + 1)
    require(len(data) <= maximum, 'file size limit')
    return data


def artifact(path, item):
    data = file_bytes(unlinked(path), item['size'])
    require(len(data) == item['size'] and digest(data) == item['sha256'], 'archive integrity drift')
    return data


def safe_name(name):
    require(isinstance(name, str) and name and '\\' not in name and '\x00' not in name, 'unsafe archive path')
    parts = name.rstrip('/').split('/')
    require(all(p not in ('', '.', '..') for p in parts), 'unsafe archive component')
    return '/'.join(parts)


def add_entry(entries, name, entry):
    require(name not in entries, 'duplicate archive member')
    entries[name] = entry


def parents(entries):
    for name in tuple(entries):
        for parent in PurePosixPath(name).parents:
            if str(parent) != '.':
                value = entries.setdefault(str(parent), ('dir',))
                require(value == ('dir',), 'member below non-directory')
    return entries


def runtime_entries(data):
    entries = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        total = 0
        for member in archive:
            require(len(entries) < 10000, 'runtime member limit')
            name = safe_name(member.name)
            require(name == 'python' or name.startswith('python/'), 'runtime root')
            require(not member.sparse and not member.mode & 0o7000, 'runtime special mode')
            require(0 <= member.size <= 64 * 1024 * 1024, 'runtime member size')
            total += member.size
            require(total <= 256 * 1024 * 1024, 'runtime expanded size')
            if member.isdir():
                entry = ('dir',)
            elif member.isfile():
                content = archive.extractfile(member).read()
                require(len(content) == member.size, 'runtime truncated member')
                entry = ('file', len(content), digest(content))
            elif member.issym():
                link = member.linkname
                require(link and not link.startswith('/') and '\\' not in link and '\x00' not in link, 'runtime link')
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), link))
                require(target.startswith('python/'), 'runtime link escape')
                entry = ('link', link, target)
            else:
                raise ValueError('CT02 bootstrap: runtime member type')
            add_entry(entries, name, entry)
    parents(entries)
    for name, entry in entries.items():
        if entry[0] == 'link':
            seen, current = {name}, entry[2]
            while current in entries and entries[current][0] == 'link':
                require(current not in seen, 'runtime link cycle')
                seen.add(current)
                current = entries[current][2]
            require(current in entries, 'unresolved runtime link')
            require(all(entries[str(p)][0] == 'dir' for p in PurePosixPath(current).parents if str(p) != '.'), 'link below link')
    require('python/bin/python3.13' in entries, 'runtime executable absent')
    return entries


def wheel_entries(data, item):
    entries, contents = {}, {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        require(len(infos) <= 10000 and sum(i.file_size for i in infos) <= 64 * 1024 * 1024, 'wheel limits')
        for info in infos:
            name = safe_name(info.filename)
            mode = info.external_attr >> 16
            require(stat.S_IFMT(mode) in (0, stat.S_IFREG, stat.S_IFDIR) and not mode & 0o7000, 'wheel member type')
            require(not info.flag_bits & 1 and info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), 'wheel encoding')
            require(info.file_size <= 16 * 1024 * 1024, 'wheel member size')
            require(not name.endswith(('.pth', '.pyc')) and PurePosixPath(name).name not in ('sitecustomize.py', 'usercustomize.py'), 'startup hook')
            require(not any(p.endswith('.data') for p in PurePosixPath(name).parts), 'wheel relocation')
            if info.is_dir():
                entry = ('dir',)
            else:
                contents[name] = archive.read(info)
                entry = ('file', len(contents[name]), digest(contents[name]))
            add_entry(entries, name, entry)
    dist = item['name'].replace('-', '_') + '-' + item['version'] + '.dist-info'
    record = dist + '/RECORD'
    require({n.split('/')[0] for n in contents if '.dist-info/' in n} == {dist}, 'wheel distribution closure')
    rows = record_rows(contents[record])
    require(set(rows) == set(contents), 'wheel RECORD closure')
    for name, content in contents.items():
        wanted = ('', '') if name == record else (record_hash(content), str(len(content)))
        require(rows[name] == wanted, 'wheel RECORD content')
    generated = set()
    if dist + '/entry_points.txt' in contents:
        config = configparser.ConfigParser(interpolation=None)
        config.optionxform = str
        config.read_string(contents[dist + '/entry_points.txt'].decode('utf-8'))
        for section in ('console_scripts', 'gui_scripts'):
            if config.has_section(section):
                for name in config[section]:
                    require(safe_name(name) == name and '/' not in name, 'script name')
                    generated.add('../../../bin/' + name)
    # Installer rewrites only RECORD and adds declared console-script rows. RECORD
    # never supplies import paths or trusted hashes; archive bytes remain authority.
    entries[record] = ('record', rows, generated)
    return parents(entries)


def record_hash(data):
    return 'sha256=' + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode('ascii')


def record_rows(data):
    rows = list(csv.reader(io.StringIO(data.decode('utf-8'))))
    require(all(len(r) == 3 for r in rows) and len({r[0] for r in rows}) == len(rows), 'RECORD row closure')
    return {r[0]: tuple(r[1:]) for r in rows}


def installed_record(data, expected, generated):
    actual = record_rows(data)
    require(set(actual) == set(expected) | generated, 'installed RECORD closure')
    require(all(actual[n] == value for n, value in expected.items()), 'installed RECORD drift')
    # These scripts are never executed or added to sys.path by this bootstrap.
    # Only their enumerated metadata rows may differ across install locations.
    for name in generated:
        h, size = actual[name]
        require(h.startswith('sha256=') and len(h) == 50 and size.isdigit(), 'generated script RECORD')


def verify_tree(root, expected):
    root = unlinked(root)
    require(root.is_dir(), 'tree root absent')
    actual = {}
    def visit(directory, prefix=''):
        with os.scandir(directory) as children:
            for child in children:
                name = prefix + child.name
                require(name in expected, 'unexpected member: ' + name)
                actual[name] = child.path
                if child.is_dir(follow_symlinks=False):
                    visit(child.path, name + '/')
    visit(root)
    require(set(actual) == set(expected), 'missing tree member')
    for name, entry in expected.items():
        path = Path(actual[name])
        mode = path.lstat().st_mode
        require(not mode & 0o7000, 'installed special mode')
        if entry[0] == 'dir':
            require(stat.S_ISDIR(mode), 'directory type drift')
        elif entry[0] == 'link':
            require(stat.S_ISLNK(mode) and os.readlink(path) == entry[1], 'link drift')
        elif entry[0] == 'record':
            installed_record(file_bytes(path, 1024 * 1024), entry[1], entry[2])
        else:
            data = file_bytes(path, entry[1])
            require(len(data) == entry[1] and digest(data) == entry[2], 'installed bytes drift: ' + name)


def verify_tools(tool_root):
    tool_root = unlinked(tool_root)
    lock_bytes = file_bytes(unlinked(REPO / 'tools/contract/requirements.lock'), 1024 * 1024)
    require(digest(lock_bytes) == LOCK_SHA, 'source lock drift')
    require(file_bytes(unlinked(tool_root / 'requirements.lock'), 1024 * 1024) == lock_bytes, 'tool root lock drift')
    lock = json.loads(lock_bytes)
    runtime = runtime_entries(artifact(tool_root / 'artifacts' / lock['runtime']['filename'], lock['runtime']))
    wheels = {}
    for item in lock['wheels']:
        entries = wheel_entries(artifact(tool_root / 'artifacts' / item['filename'], item), item)
        for name, entry in entries.items():
            require(name not in wheels or wheels[name] == entry == ('dir',), 'overlapping wheels')
            wheels[name] = entry
    verify_tree(tool_root / 'artifacts/runtime', runtime)
    site = tool_root / '.venv/lib/python3.13/site-packages'
    verify_tree(site, wheels)
    return tool_root / 'artifacts/runtime/python/bin/python3.13', site


def child_command(python, site, mode, root=ROOT):
    candidate = root if mode.startswith('ct02') else root.parent / 'identity_v1'
    if mode.endswith('tests'):
        code = "import sys,unittest;sys.path.append(sys.argv[1]);suite=unittest.defaultTestLoader.discover(sys.argv[2],pattern='test_*.py');result=unittest.TextTestRunner().run(suite);sys.exit(not result.wasSuccessful())"
        args = [str(site), str(candidate / 'tests')]
    else:
        code = "import sys,runpy;sys.path.append(sys.argv.pop(1));script=sys.argv.pop(1);sys.argv=[script,'--self-test'];runpy.run_path(script,run_name='__main__')"
        args = [str(site), str(candidate / ('validate_lineage.py' if mode.startswith('ct02') else 'validate.py'))]
    return [str(python), '-I', '-S', '-B', '-c', code, *args]


def main():
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, 'use trusted host Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    parser.add_argument('mode', choices=('ct02-fixtures', 'ct02-tests', 'ct01-fixtures', 'ct01-tests'))
    args = parser.parse_args()
    python, site = verify_tools(args.tool_root)
    result = subprocess.run(child_command(python, site, args.mode), cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    # Detect ordinary drift over the run too; this is not a filesystem-race sandbox.
    verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
