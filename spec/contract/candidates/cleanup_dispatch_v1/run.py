#!/usr/bin/env python3
"""CT137 isolated cleanup Dispatch Reliability observations and outcomes; no calls."""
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
REVISION = 'veronica-blueprint-kernel-v1-revision-0029'
EXPECTED_TESTS = 14


def subject_bytes(path):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT128 source path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise RuntimeError('CT128 source bound')
    return raw


pins = types.ModuleType('_ct137_pins')
exec(compile(subject_bytes(ROOT/'pins.py'), str(ROOT/'pins.py'), 'exec'), pins.__dict__)
relative = 'spec/contract/candidates/resource_completion_v1/run.py'
raw = subject_bytes(REPO/relative)
if hashlib.sha256(raw).hexdigest() != pins.FILES[relative]:
    raise RuntimeError('CT137 bootstrap bytes')
resource_launcher = types.ModuleType('_ct137_resource_launcher')
resource_launcher.__file__ = str(REPO/relative)
sys.modules[resource_launcher.__name__] = resource_launcher
exec(compile(raw, str(REPO/relative), 'exec'), resource_launcher.__dict__)
loader = resource_launcher.loader


def verify_sources():
    for name in ('run.py', 'pins.py', 'validate_dispatch.py', 'README.md', 'ENCODING.md', 'tests/test_dispatch.py'):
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


_resource = None


def resource():
    global _resource
    if _resource is None:
        _resource = load('_ct137_resource', 'spec/contract/candidates/resource_completion_v1/validate_completion.py',
                         {'run': resource_launcher})
    return _resource


def resource_fixtures():
    return load('_ct137_resource_fixtures', 'spec/contract/candidates/resource_completion_v1/tests/test_completion.py',
                {'validate_completion': resource()})


def blueprint_check():
    verify_sources()
    resource_launcher.blueprint_check()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('tests',))
    parser.add_argument('--tool-root', type=Path, default=REPO/'tools/contract')
    args = parser.parse_args()
    blueprint_check()
    tools = loader.load_checked('_ct137_tools', REPO/'spec/contract/candidates/lineage_v1/run.py',
                                pins.FILES['spec/contract/candidates/lineage_v1/run.py'])
    python, site = tools.verify_tools(args.tool_root)
    code = "import sys,unittest\nsys.path.extend(sys.argv[1:4])\nimport test_dispatch as t\nimport validate_dispatch as v\nv.check_source()\nsuite=unittest.defaultTestLoader.loadTestsFromModule(t)\nassert suite.countTestCases()==int(sys.argv[4])==14\nr=unittest.TextTestRunner(verbosity=2,failfast=True).run(suite)\nv.check_source()\nsys.exit(not r.wasSuccessful())\n"
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(ROOT/'tests'),
                             str(EXPECTED_TESTS)], cwd=REPO, env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'})
    blueprint_check()
    tools.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
