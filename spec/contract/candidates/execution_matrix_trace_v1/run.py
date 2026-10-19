#!/usr/bin/env python3
"""CT75 offline finite trace launcher; no installation or platform issuance."""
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
    if not path.is_file() or any(p.is_symlink() for p in (path, *path.parents)):
        raise RuntimeError('CT75 nonsymlink file required: ' + str(path))
    with path.open('rb') as source:
        data = source.read(1048577)
    if len(data) > 1048576:
        raise RuntimeError('CT75 input size')
    return data


def load(name, path, sha=None):
    data = read(path)
    if sha is not None and hashlib.sha256(data).hexdigest() != sha:
        raise RuntimeError('CT75 byte drift: ' + str(path))
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(data, str(path), 'exec'), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


pins = load('_ct75_pins', ROOT / 'pins.py')


def verify_sources():
    for relative, sha in pins.FILES.items():
        if hashlib.sha256(read(REPO / relative)).hexdigest() != sha:
            raise RuntimeError('CT75 upstream drift: ' + relative)


def original_launcher():
    verify_sources()
    relative = 'spec/contract/candidates/execution_v1/run.py'
    return load('_ct75_native_launcher', REPO / relative, pins.FILES[relative])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('verify', 'tests', 'fixtures', 'boundaries'))
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    native = original_launcher()
    boundary = native.load_checked('_ct75_bootstrap', ROOT.parent / 'lineage_v1/run.py', native.BOOTSTRAP_SHA)
    python, site = boundary.verify_tools(args.tool_root)
    native.blueprint_check()
    code = '''import sys,unittest
sys.path.extend(sys.argv[1:3])
import validate_trace as v
suite=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py')
def cases(node):
    for item in node:
        if isinstance(item,unittest.TestSuite):yield from cases(item)
        else:yield item
own=list(cases(suite))
assert len(own)==14 and len({t.id() for t in own})==14
own.sort(key=lambda t:(type(t).__name__=='NativeTests',t.id()))
upstream=list(cases(unittest.defaultTestLoader.loadTestsFromTestCase(v.fixture.ExecutionTests)))
assert len(upstream)==41 and len({t.id() for t in upstream})==41
selected=own if sys.argv[4]=='boundaries' else own+upstream
assert len({t.id() for t in selected})==len(selected)
print('ct75 unique methods own=14 upstream=41 selected=%d'%len(selected),flush=True)
result=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(selected))
v.launcher.verify_sources()
sys.exit(not result.wasSuccessful())
'''
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site),
                             str(ROOT), str(ROOT / 'tests'), args.mode], cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    verify_sources()
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
