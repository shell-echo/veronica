#!/usr/bin/env python3
"""CT79 isolated offline WorkOrder observation launcher."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use Python -I -S -B')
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
        raise RuntimeError('CT79 nonsymlink input required')
    with path.open('rb') as stream: raw = stream.read(1048577)
    if len(raw) > 1048576: raise RuntimeError('CT79 input size')
    return raw


def load(name, path, sha=None):
    raw = read(path)
    if sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise RuntimeError('CT79 input byte drift: ' + str(path))
    module = types.ModuleType(name); module.__file__ = str(path)
    sys.modules[name] = module
    try: exec(compile(raw, str(path), 'exec'), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


pins = load('_ct79_pins', ROOT / 'pins.py')


def verify_sources():
    for relative, sha in pins.FILES.items():
        if hashlib.sha256(read(REPO / relative)).hexdigest() != sha:
            raise RuntimeError('CT79 upstream drift: ' + relative)


def base_launcher():
    verify_sources()
    relative = 'spec/contract/candidates/execution_publication_v1/run.py'
    return load('_ct79_parent_launcher', REPO / relative, pins.FILES[relative])


def load_base():
    launch = base_launcher()
    previous = {name: sys.modules.get(name) for name in ('run', 'pins')}
    try:
        sys.modules['run'] = launch
        relative = 'spec/contract/candidates/execution_publication_v1/pins.py'
        sys.modules['pins'] = load('_ct79_parent_pins', REPO / relative, pins.FILES[relative])
        relative = 'spec/contract/candidates/execution_publication_v1/validate_execution_publication.py'
        return load('_ct79_parent', REPO / relative, pins.FILES[relative])
    finally:
        for name, old in previous.items():
            if old is None: sys.modules.pop(name, None)
            else: sys.modules[name] = old


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('smoke', 'tests'))
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    base = base_launcher()
    bootstrap = base.load_checked('_ct79_bootstrap', ROOT.parent / 'lineage_v1/run.py', base.BOOTSTRAP_SHA)
    python, site = bootstrap.verify_tools(args.tool_root)
    base.blueprint_check()
    code = '''import sys,unittest
sys.path.extend(sys.argv[1:3])
import test_workorder_observation as t
t.v.check_source()
def flatten(node):
 for item in node:
  if isinstance(item,unittest.TestSuite):yield from flatten(item)
  else:yield item
selected=list(flatten(unittest.defaultTestLoader.loadTestsFromModule(t)))
assert len(selected)==len({x.id() for x in selected})==30
if sys.argv[3]=='smoke':
 names=['test_actual_workorder_lifecycle','test_pending_delivery_requires_current_authorization','test_workorder_only_successor_is_not_hidden_by_run']
 selected=sorted([x for x in selected if x._testMethodName in names],key=lambda x:names.index(x._testMethodName))
 assert len(selected)==3
print('ct79 unique methods selected=%d'%len(selected),flush=True)
r=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(selected))
t.v.launcher.verify_sources()
sys.exit(not r.wasSuccessful())
'''
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT / 'tests'), args.mode],
        cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    verify_sources(); bootstrap.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__': sys.exit(main())
