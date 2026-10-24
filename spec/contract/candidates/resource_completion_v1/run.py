#!/usr/bin/env python3
"""CT135 isolated BP04 cleanup execution admission profile."""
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
REVISION = 'veronica-blueprint-kernel-v1-revision-0029'
EXPECTED_TESTS = 54
ADMISSION_TESTS = {40, 43, 44, 45, *range(48, 54)}
BINDING_TESTS = {0, 6, 13, 16, 25, 34, 38, 39, *range(40, 48)}
DISPATCH_BASIS_TESTS = {28, 34, 35, *range(36, 40)}
RECONCILIATION_TESTS = {0, 13, 16, 20, 22, 23, 24, *range(28, 36)}
CLEANUP_TESTS = {0, 2, 3, 5, 6, 13, 16, 19, *range(20, 28)}


def subject_bytes(path):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT128 source path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise RuntimeError('CT128 source bound')
    return raw


pins = types.ModuleType('_ct128_pins')
exec(compile(subject_bytes(ROOT/'pins.py'), str(ROOT/'pins.py'), 'exec'), pins.__dict__)
relative = 'spec/contract/candidates/execution_completion_v1/run.py'
raw = subject_bytes(REPO/relative)
if hashlib.sha256(raw).hexdigest() != pins.FILES[relative]:
    raise RuntimeError('CT128 bootstrap bytes')
settlement_launcher = types.ModuleType('_ct128_settlement_launcher')
settlement_launcher.__file__ = str(REPO/relative)
sys.modules[settlement_launcher.__name__] = settlement_launcher
exec(compile(raw, str(REPO/relative), 'exec'), settlement_launcher.__dict__)
loader = settlement_launcher.loader


def verify_sources():
    for name in ('run.py', 'pins.py', 'validate_completion.py', 'README.md', 'ENCODING.md', 'tests/test_completion.py'):
        subject_bytes(ROOT/name)
    for name, sha in pins.FILES.items():
        loader.checked(REPO/name, sha)


def load(name, relative, imports):
    verify_sources()
    previous = {key: sys.modules.get(key) for key in imports}
    paths = sys.path[:]
    try:
        sys.modules.update(imports)
        return loader.load_checked(name, REPO/relative, pins.FILES[relative])
    finally:
        sys.path[:] = paths
        for key, value in previous.items():
            if value is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = value


_settlement = None


def settlement():
    global _settlement
    if _settlement is None:
        verify_sources()
        _settlement = load('_ct128_completion',
            'spec/contract/candidates/execution_completion_v1/validate_settlement.py',
            {'run': settlement_launcher})
    return _settlement


def settlement_fixtures():
    return load('_ct128_completion_fixtures',
        'spec/contract/candidates/execution_completion_v1/tests/test_settlement.py',
        {'validate_settlement': settlement()})


def blueprint_check():
    verify_sources()
    relative = 'spec/blueprint/revisions/' + REVISION + '/verify_revision.py'
    verifier = loader.load_checked('_ct134_blueprint', REPO/relative, pins.FILES[relative])
    argv = sys.argv
    try:
        sys.argv = [str(REPO/relative), '--root', str(REPO),
                    '--expected-revision-id', REVISION, '--expected-blueprint-digest',
                    'sha256:be66414d114b4d2f315009792727877b365959b224cb530e081a96171eec6386',
                    '--require-accepted', '--trusted-authority-id', 'veronica-repository-owner',
                    '--trusted-record-id', '0fad3ceb-68af-46a7-8036-dcf39638f714',
                    '--trusted-record-digest', 'sha256:66328ca1d2eb560ecc7c87c428104902b338b4d7d3b93495fe82445b9609aca4']
        with contextlib.redirect_stdout(io.StringIO()):
            if verifier.main() != 0:
                raise RuntimeError('CT134 accepted r29 input rejected')
    finally:
        sys.argv = argv
    settlement_launcher.blueprint_check()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('tests', 'cleanup', 'reconciliation', 'dispatch_basis', 'binding', 'admission'))
    parser.add_argument('--tool-root', type=Path, default=REPO/'tools/contract')
    args = parser.parse_args()
    blueprint_check()
    tools = loader.load_checked('_ct128_tools', REPO/'spec/contract/candidates/lineage_v1/run.py',
                                pins.FILES['spec/contract/candidates/lineage_v1/run.py'])
    python, site = tools.verify_tools(args.tool_root)
    code = "import sys,unittest\nsys.path.extend(sys.argv[1:4])\nimport test_completion as t\nimport validate_completion as v\nv.check_source()\ndef flatten(node):\n    for item in node:\n        if isinstance(item,unittest.TestSuite):yield from flatten(item)\n        else:yield item\ntests=list(flatten(unittest.defaultTestLoader.loadTestsFromModule(t)))\nassert len(tests)==len({x.id() for x in tests})==int(sys.argv[4])>0\nselected=[x for x in tests if int(x._testMethodName.split('_')[1]) in set(map(int,sys.argv[5].split(',')))] if sys.argv[5] else tests\nassert selected and len(selected)==len({x.id() for x in selected})\nselected.sort(key=lambda x:(int(x._testMethodName.split('_')[1])<48,x.id()))\nprint('CT135 selected unique methods=%d of %d'%(len(selected),len(tests)),flush=True)\nr=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(selected))\nv.check_source()\nsys.exit(not r.wasSuccessful())\n"
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site),
                             str(ROOT), str(ROOT/'tests'), str(EXPECTED_TESTS),
                             ','.join(map(str, sorted({'admission': ADMISSION_TESTS, 'reconciliation': RECONCILIATION_TESTS, 'cleanup': CLEANUP_TESTS, 'dispatch_basis': DISPATCH_BASIS_TESTS, 'binding': BINDING_TESTS}[args.mode]))) if args.mode != 'tests' else ''], cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    blueprint_check()
    tools.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
