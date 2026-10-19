#!/usr/bin/env python3
"""CT84 offline failed/cancelled-child current-result parent continuation with unchanged admitted native tools."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use host Python -I -S -B')
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]


def read(path):
    path = Path(os.path.abspath(path))
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT84 nonsymlink input required: ' + str(path))
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise RuntimeError('CT84 input size')
    return raw


def load(name, path, sha=None):
    raw = read(path)
    if sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise RuntimeError('CT84 pinned input drift: ' + str(path))
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), 'exec'), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


pins = load('_ct84_pins', ROOT / 'pins.py')


def verify_sources():
    for relative in ('run.py', 'pins.py', 'validate_parent_terminal.py', 'tests/test_parent_terminal.py'):
        read(ROOT / relative)
    for relative, sha in pins.FILES.items():
        if hashlib.sha256(read(REPO / relative)).hexdigest() != sha:
            raise RuntimeError('CT84 upstream drift: ' + relative)


def base_launcher():
    verify_sources()
    path = 'spec/contract/candidates/parent_result_continuation_v1/run.py'
    return load('_ct84_source_launcher', REPO / path, pins.FILES[path])


def load_base():
    launch = base_launcher()
    previous = sys.modules.get('run')
    try:
        sys.modules['run'] = launch
        path = 'spec/contract/candidates/parent_result_continuation_v1/validate_parent_continuation.py'
        return load('_ct84_parent', REPO / path, pins.FILES[path])
    finally:
        if previous is None: sys.modules.pop('run', None)
        else: sys.modules['run'] = previous


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('smoke', 'tests'))
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    verify_sources()
    path = 'spec/contract/candidates/execution_authority_v1/run.py'
    parent = base_launcher()
    auth = load('_ct84_authority_launcher', REPO / path, parent.pins.FILES[path])
    bootstrap = auth.load_checked('_ct84_bootstrap', ROOT.parent / 'lineage_v1/run.py', auth.BOOTSTRAP_SHA)
    python, site = bootstrap.verify_tools(args.tool_root)
    auth.blueprint_check()
    code = '''import sys,unittest
sys.path.extend(sys.argv[1:3])
import test_parent_terminal as t
t.v.b.r.check_source();t.v.b.n.check_source()
def flatten(node):
    for item in node:
        if isinstance(item,unittest.TestSuite):yield from flatten(item)
        else:yield item
selected=list(flatten(unittest.defaultTestLoader.loadTestsFromModule(t)))
assert len(selected)==len({x.id() for x in selected})==24
if sys.argv[3]=='smoke':
    names=['test_failed_child_current_authorized_continuation','test_cancelled_child_current_authorized_continuation','test_late_source_conflict_blocks']
    selected=sorted([x for x in selected if x._testMethodName in names],key=lambda x:names.index(x._testMethodName))
    assert len(selected)==3
print('ct84 unique methods selected=%d'%len(selected),flush=True)
r=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(selected))
t.v.launcher.verify_sources()
sys.exit(not r.wasSuccessful())
'''
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT / 'tests'), args.mode],
                            cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    verify_sources()
    bootstrap.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
