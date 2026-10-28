#!/usr/bin/env python3
"""CT127 isolated real Execution completion settlement profile."""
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
        raise RuntimeError('CT127 source path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise RuntimeError('CT127 source bound')
    return raw


pins = types.ModuleType('_ct127_pins')
exec(compile(subject_bytes(ROOT/'pins.py'), str(ROOT/'pins.py'), 'exec'), pins.__dict__)
relative = 'spec/contract/candidates/completion_publication_v1/run.py'
raw = subject_bytes(REPO/relative)
if hashlib.sha256(raw).hexdigest() != pins.FILES[relative]:
    raise RuntimeError('CT127 bootstrap bytes')
completion_launcher = types.ModuleType('_ct127_completion_launcher')
completion_launcher.__file__ = str(REPO/relative)
sys.modules[completion_launcher.__name__] = completion_launcher
exec(compile(raw, str(REPO/relative), 'exec'), completion_launcher.__dict__)
loader = completion_launcher.loader


def verify_sources():
    for name in ('run.py', 'pins.py', 'validate_settlement.py', 'README.md', 'ENCODING.md', 'tests/test_settlement.py'):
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


_completion = None


def completion():
    global _completion
    if _completion is None:
        verify_sources()
        _completion = load('_ct127_completion',
            'spec/contract/candidates/completion_publication_v1/validate_completion.py',
            {'run': completion_launcher})
    return _completion


def completion_fixtures():
    return load('_ct127_completion_fixtures',
        'spec/contract/candidates/completion_publication_v1/tests/test_completion.py',
        {'validate_completion': completion()})


def blueprint_check():
    verify_sources()
    completion_launcher.blueprint_check()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('tests',))
    parser.add_argument('--tool-root', type=Path, default=REPO/'tools/contract')
    args = parser.parse_args()
    blueprint_check()
    tools = loader.load_checked('_ct127_tools', REPO/'spec/contract/candidates/lineage_v1/run.py',
                                pins.FILES['spec/contract/candidates/lineage_v1/run.py'])
    python, site = tools.verify_tools(args.tool_root)
    code = "import sys,unittest\nsys.path.extend(sys.argv[1:4])\nimport test_settlement as t\nimport validate_settlement as v\nv.check_source()\ndef flatten(node):\n    for item in node:\n        if isinstance(item,unittest.TestSuite):yield from flatten(item)\n        else:yield item\ntests=list(flatten(unittest.defaultTestLoader.loadTestsFromModule(t)))\nassert len(tests)==len({x.id() for x in tests})==int(sys.argv[4])>0\nprint('CT127 full unique methods=%d'%len(tests),flush=True)\nr=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(tests))\nv.check_source()\nsys.exit(not r.wasSuccessful())\n"
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site),
                             str(ROOT), str(ROOT/'tests'), str(EXPECTED_TESTS)], cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    blueprint_check()
    tools.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
