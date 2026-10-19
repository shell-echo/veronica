#!/usr/bin/env python3
"""CT77 offline private result-source consumer; uses the admitted native tool root."""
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
        raise RuntimeError('CT77 nonsymlink file required: ' + str(path))
    with path.open('rb') as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise RuntimeError('CT77 source size')
    return data


def load(name, path, sha=None):
    raw = read(path)
    if sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise RuntimeError('CT77 source drift: ' + str(path))
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), 'exec'), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


pins = load('_ct77_pins', ROOT / 'pins.py')


def verify_sources():
    for relative in ('run.py', 'pins.py', 'validate_result_consumption.py', 'tests/test_result_consumption.py'):
        read(ROOT / relative)
    for relative, sha in pins.FILES.items():
        if hashlib.sha256(read(REPO / relative)).hexdigest() != sha:
            raise RuntimeError('CT77 upstream drift: ' + relative)


def native(family, module):
    verify_sources()
    prefix = 'spec/contract/candidates/' + family + '/'
    prior = sys.modules.get('run')
    try:
        launch = load('_ct77_' + family + '_run', REPO / (prefix + 'run.py'), pins.FILES[prefix + 'run.py'])
        sys.modules['run'] = launch
        return load('_ct77_' + family, REPO / (prefix + module), pins.FILES[prefix + module])
    finally:
        if prior is None:
            sys.modules.pop('run', None)
        else:
            sys.modules['run'] = prior


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('smoke', 'tests'))
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    verify_sources()
    prefix = 'spec/contract/candidates/execution_v1/run.py'
    launch = load('_ct77_native_launcher', REPO / prefix, pins.FILES[prefix])
    boundary = launch.load_checked('_ct77_bootstrap', ROOT.parent / 'lineage_v1/run.py', launch.BOOTSTRAP_SHA)
    python, site = boundary.verify_tools(args.tool_root)
    launch.blueprint_check()
    code = '''import sys,unittest
sys.path.extend(sys.argv[1:3])
import test_result_consumption as t
t.v.e.check_source()
t.v.s.check_source()
suite=unittest.defaultTestLoader.loadTestsFromModule(t)
def flatten(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):yield from flatten(item)
        else:yield item
selected=list(flatten(suite))
assert len(selected)==42 and len({x.id() for x in selected})==42
if sys.argv[3]=='smoke':selected=[x for x in selected if x._testMethodName in ('test_positive_native_result_close','test_witness_mutations','test_late_conflict_survives_refusal')]
print('ct77 unique methods selected=%d'%len(selected),flush=True)
r=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(selected))
t.v.launcher.verify_sources()
sys.exit(not r.wasSuccessful())
'''
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site),
                             str(ROOT / 'tests'), args.mode], cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    verify_sources()
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
