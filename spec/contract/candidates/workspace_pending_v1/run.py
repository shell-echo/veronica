#!/usr/bin/env python3
"""CT118 isolated joint native producer; reuse the admitted CT117/CT06 launchers."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use host Python -I -S -B')
import argparse
import hashlib
from pathlib import Path
import subprocess
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
EXPECTED_TESTS = 22


def subject_bytes(path):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT118 source path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise RuntimeError('CT118 source bound')
    return raw


pins = types.ModuleType('_ct118_pins')
exec(compile(subject_bytes(ROOT/'pins.py'), str(ROOT/'pins.py'), 'exec'), pins.__dict__)
relative = 'spec/contract/candidates/workspace_resource_scope_v1/run.py'
raw = subject_bytes(REPO/relative)
if hashlib.sha256(raw).hexdigest() != pins.FILES[relative]:
    raise RuntimeError('CT118 bootstrap bytes')
scope_launcher = types.ModuleType('_ct118_scope_launcher')
scope_launcher.__file__ = str(REPO/relative)
sys.modules[scope_launcher.__name__] = scope_launcher
exec(compile(raw, str(REPO/relative), 'exec'), scope_launcher.__dict__)
loader = scope_launcher.context_launcher


def verify_sources():
    for name in ('run.py', 'pins.py', 'validate_pending.py', 'schemas/pending.schema.json'):
        subject_bytes(ROOT/name)
    for name, sha in pins.FILES.items():
        loader.checked(REPO/name, sha)


def load(folder, name, filename, imports=None):
    verify_sources()
    imports = imports or {}
    previous = {key: sys.modules.get(key) for key in imports}
    paths = sys.path[:]
    try:
        sys.modules.update(imports)
        relative = 'spec/contract/candidates/'+folder+'/'+filename
        return loader.load_checked(name, REPO/relative, pins.FILES[relative])
    finally:
        sys.path[:] = paths
        for key, value in previous.items():
            if value is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = value


_scope = _execution = _execution_launcher = None


def scope():
    global _scope
    if _scope is None:
        _scope = load('workspace_resource_scope_v1', '_ct118_scope', 'validate_workspace_scope.py',
                      {'run': scope_launcher})
    return _scope


def execution_bootstrap():
    global _execution_launcher
    if _execution_launcher is None:
        _execution_launcher = load('execution_v1', '_ct118_execution_launcher', 'run.py')
    return _execution_launcher


def execution():
    global _execution
    if _execution is None:
        _execution = load('execution_v1', '_ct118_execution', 'validate_execution.py',
                          {'run': execution_bootstrap()})
    return _execution


def scope_fixtures():
    return load('workspace_resource_scope_v1', '_ct118_scope_fixtures', 'tests/test_workspace_scope.py',
                {'validate_workspace_scope': scope()})


def execution_fixtures():
    return load('execution_v1', '_ct118_execution_fixtures', 'tests/test_execution_contract.py',
                {'validate_execution': execution(), 'run': execution_bootstrap()})


def blueprint_check():
    verify_sources()
    scope_launcher.blueprint_check()
    execution_bootstrap().blueprint_check()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('tests',))
    parser.add_argument('--tool-root', type=Path, default=REPO/'tools/contract')
    args = parser.parse_args()
    blueprint_check()
    subject_bytes(ROOT/'tests/test_pending.py')
    name = 'spec/contract/candidates/lineage_v1/run.py'
    boundary = loader.load_checked('_ct118_tools', REPO/name, pins.FILES[name])
    python, site = boundary.verify_tools(args.tool_root)
    code = '''import sys,unittest
sys.path.extend(sys.argv[1:4])
import test_pending as t
t.v.check_source()
def flatten(node):
    for item in node:
        if isinstance(item,unittest.TestSuite):yield from flatten(item)
        else:yield item
tests=list(flatten(unittest.defaultTestLoader.loadTestsFromModule(t)))
assert len(tests)==len({x.id() for x in tests})==int(sys.argv[4])>0
print('CT118 full unique methods=%d'%len(tests),flush=True)
r=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(tests))
t.v.launcher.verify_sources()
sys.exit(not r.wasSuccessful())
'''
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site),
                             str(ROOT), str(ROOT/'tests'), str(EXPECTED_TESTS)], cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    verify_sources()
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
