#!/usr/bin/env python3
"""CT76 offline terminal consumer conformance; no issuance or installation."""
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
        raise RuntimeError('CT76 nonsymlink file required: ' + str(path))
    with path.open('rb') as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise RuntimeError('CT76 input size')
    return data


def load(name, path, sha=None):
    data = read(path)
    if sha is not None and hashlib.sha256(data).hexdigest() != sha:
        raise RuntimeError('CT76 byte drift: ' + str(path))
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(data, str(path), 'exec'), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


pins = load('_ct76_pins', ROOT / 'pins.py')


def verify_sources():
    for relative, sha in pins.FILES.items():
        if hashlib.sha256(read(REPO / relative)).hexdigest() != sha:
            raise RuntimeError('CT76 upstream drift: ' + relative)


def original_launcher():
    verify_sources()
    path = 'spec/contract/candidates/execution_v1/run.py'
    return load('_ct76_native_launcher', REPO / path, pins.FILES[path])


def load_helpers():
    verify_sources()
    path = 'spec/contract/candidates/execution_matrix_trace_v1/'
    previous, paths = sys.modules.get('run'), list(sys.path)
    try:
        upstream = load('_ct76_matrix_launcher', REPO / (path + 'run.py'), pins.FILES[path + 'run.py'])
        sys.modules['run'] = upstream
        return load('_ct76_matrix_helpers', REPO / (path + 'validate_trace.py'), pins.FILES[path + 'validate_trace.py'])
    finally:
        sys.path[:] = paths
        if previous is None:
            sys.modules.pop('run', None)
        else:
            sys.modules['run'] = previous


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('graph', 'verify', 'tests', 'fixtures', 'boundaries', 'counterexamples'))
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    native = original_launcher()
    boundary = native.load_checked('_ct76_bootstrap', ROOT.parent / 'lineage_v1/run.py', native.BOOTSTRAP_SHA)
    python, site = boundary.verify_tools(args.tool_root)
    native.blueprint_check()
    code = '''import json,sys,unittest
sys.path.extend(sys.argv[1:3])
import validate_terminal as v
if sys.argv[4]=='graph':
    print(json.dumps(v.expected_graph(),ensure_ascii=False,indent=2));sys.exit(0)
v.load_graph()
def cases(node):
    for item in node:
        if isinstance(item,unittest.TestSuite):yield from cases(item)
        else:yield item
own=list(cases(unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py')))
assert len(own)==33 and len({t.id() for t in own})==33
own.sort(key=lambda t:(type(t).__name__=='NativeTests',t.id()))
upstream=list(cases(unittest.defaultTestLoader.loadTestsFromTestCase(v.fixture.ExecutionTests)))
assert len(upstream)==41 and len({t.id() for t in upstream})==41
mode=sys.argv[4]
selected=([t for t in own if type(t).__name__=='TraceTests'] if mode=='boundaries' else
          [t for t in own if type(t).__name__=='NativeTests'] if mode=='counterexamples' else own+upstream)
assert len({t.id() for t in selected})==len(selected)
print('ct76 unique methods own=33 upstream=41 selected=%d'%len(selected),flush=True)
result=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(selected))
if result.wasSuccessful() and mode!='boundaries':print(json.dumps(v.execution_summary(),sort_keys=True),flush=True)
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
