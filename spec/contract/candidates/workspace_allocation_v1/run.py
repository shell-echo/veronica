#!/usr/bin/env python3
"""CT119 isolated BP04 allocation profile; reuse verified native producers."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use host Python -I -S -B')
import argparse
from pathlib import Path
import hashlib
import subprocess
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
EXPECTED_TESTS = 22


def subject_bytes(path):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT119 source path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise RuntimeError('CT119 source bound')
    return raw


pins = types.ModuleType('_ct119_pins')
exec(compile(subject_bytes(ROOT/'pins.py'), str(ROOT/'pins.py'), 'exec'), pins.__dict__)
relative = 'spec/contract/candidates/workspace_pending_v1/run.py'
raw = subject_bytes(REPO/relative)
if hashlib.sha256(raw).hexdigest() != pins.FILES[relative]:
    raise RuntimeError('CT119 bootstrap bytes')
pending_launcher = types.ModuleType('_ct119_pending_launcher')
pending_launcher.__file__ = str(REPO/relative)
sys.modules[pending_launcher.__name__] = pending_launcher
exec(compile(raw, str(REPO/relative), 'exec'), pending_launcher.__dict__)
loader = pending_launcher.loader


def verify_sources():
    for name in ('run.py', 'pins.py', 'validate_allocation.py', 'schemas/allocation.schema.json'):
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


_pending = None


def pending():
    global _pending
    if _pending is None:
        _pending = load('_ct119_pending', 'spec/contract/candidates/workspace_pending_v1/validate_pending.py',
                        {'run': pending_launcher})
    return _pending


def pending_fixtures():
    return load('_ct119_pending_fixtures', 'spec/contract/candidates/workspace_pending_v1/tests/test_pending.py',
                {'validate_pending': pending()})


def blueprint_check():
    verify_sources()
    pending_launcher.blueprint_check()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('tests',))
    parser.add_argument('--tool-root', type=Path, default=REPO/'tools/contract')
    args = parser.parse_args()
    blueprint_check()
    subject_bytes(ROOT/'tests/test_allocation.py')
    name = 'spec/contract/candidates/lineage_v1/run.py'
    boundary = loader.load_checked('_ct119_tools', REPO/name, pins.FILES[name])
    python, site = boundary.verify_tools(args.tool_root)
    code = "import sys,unittest\nsys.path.extend(sys.argv[1:4])\nimport test_allocation as t\nt.v.check_source()\ndef flatten(node):\n    for item in node:\n        if isinstance(item,unittest.TestSuite):yield from flatten(item)\n        else:yield item\ntests=list(flatten(unittest.defaultTestLoader.loadTestsFromModule(t)))\nassert len(tests)==len({x.id() for x in tests})==int(sys.argv[4])>0\nprint('CT119 full unique methods=%d'%len(tests),flush=True)\nr=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(tests))\nt.v.launcher.verify_sources()\nsys.exit(not r.wasSuccessful())\n"
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site),
                             str(ROOT), str(ROOT/'tests'), str(EXPECTED_TESTS)], cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    verify_sources()
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
