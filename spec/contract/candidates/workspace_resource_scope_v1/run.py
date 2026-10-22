#!/usr/bin/env python3
"""CT116 offline r28 profile; reuse CT07 byte/tool admission and native owner."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use host Python -I -S -B')
import argparse
import contextlib
import hashlib
import io
from pathlib import Path
import subprocess
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
CONTEXT = REPO / 'spec/contract/candidates/context_v1'
REVISION = 'veronica-blueprint-kernel-v1-revision-0028'
BLUEPRINT = REPO / 'spec/blueprint/revisions' / REVISION
CONTEXT_RUN_SHA = 'e1068970c2585768a232cc3ea78c3e30e9943814bba954f06f8d2ce159ad5dc3'
def subject_bytes(path):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT116 source path')
    with path.open('rb') as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise RuntimeError('CT116 source bound')
    return data


path = CONTEXT / 'run.py'
raw = subject_bytes(path)
if hashlib.sha256(raw).hexdigest() != CONTEXT_RUN_SHA:
    raise RuntimeError('CT116 bootstrap bytes')
context_launcher = types.ModuleType('_ct116_context_launcher')
context_launcher.__file__ = str(path)
sys.modules[context_launcher.__name__] = context_launcher
exec(compile(raw, str(path), 'exec'), context_launcher.__dict__)
pins = types.ModuleType('_ct116_pins')
exec(compile(subject_bytes(ROOT / 'pins.py'), str(ROOT / 'pins.py'), 'exec'), pins.__dict__)


def verify_sources():
    for relative in ('run.py', 'pins.py', 'validate_workspace_scope.py',
                     'schemas/workspace_scope.schema.json', 'tests/test_workspace_scope.py'):
        subject_bytes(ROOT / relative)
    for name, sha in pins.FILES.items():
        context_launcher.checked(REPO / name, sha)


def blueprint_check():
    verify_sources()
    name = 'spec/blueprint/revisions/' + REVISION + '/verify_revision.py'
    verifier = context_launcher.load_checked('_ct116_blueprint', REPO / name, pins.FILES[name])
    argv = sys.argv
    try:
        sys.argv = [str(BLUEPRINT / 'verify_revision.py'), '--root', str(REPO),
                    '--expected-revision-id', REVISION, '--expected-blueprint-digest',
                    'sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba',
                    '--require-accepted', '--trusted-authority-id', 'veronica-repository-owner',
                    '--trusted-record-id', '247ced43-ce08-470b-953f-957b022ede7d',
                    '--trusted-record-digest', 'sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55']
        with contextlib.redirect_stdout(io.StringIO()):
            if verifier.main() != 0:
                raise RuntimeError('CT116 accepted r28 input rejected')
    finally:
        sys.argv = argv
    context_launcher.blueprint_check()


def _context_module(name, relative, imports):
    verify_sources()
    previous = {key: sys.modules.get(key) for key in imports}
    try:
        sys.modules.update(imports)
        file = 'spec/contract/candidates/context_v1/' + relative
        return context_launcher.load_checked(name, REPO / file, pins.FILES[file])
    finally:
        for key, value in previous.items():
            if value is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = value


_context = None


def native_context():
    global _context
    if _context is None:
        _context = _context_module('_ct116_context', 'validate_context.py', {'run': context_launcher})
    return _context


def context_fixtures():
    return _context_module('_ct116_native_fixtures', 'tests/test_context_contract.py',
                           {'validate_context': native_context()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('tests',))
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    blueprint_check()
    boundary = context_launcher.load_checked('_ct116_tools', CONTEXT.parent / 'lineage_v1/run.py',
                                              context_launcher.BOOTSTRAP_SHA)
    python, site = boundary.verify_tools(args.tool_root)
    code = '''import sys,unittest
sys.path.extend(sys.argv[1:4])
import test_workspace_scope as t
t.v.check_source()
suite=unittest.defaultTestLoader.loadTestsFromModule(t)
def flatten(node):
    for x in node:
        if isinstance(x,unittest.TestSuite):yield from flatten(x)
        else:yield x
tests=list(flatten(suite))
assert len(tests)==len({x.id() for x in tests})==23
print('CT116 full unique methods=%d'%len(tests),flush=True)
result=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(tests))
t.v.launcher.verify_sources()
sys.exit(not result.wasSuccessful())
'''
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code,
                             str(site), str(ROOT), str(ROOT / 'tests')], cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    verify_sources()
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
