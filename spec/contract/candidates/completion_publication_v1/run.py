#!/usr/bin/env python3
"""CT125 isolated protected Context boundary mapping; reuse verified native producers."""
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
EXPECTED_TESTS = 24


def subject_bytes(path):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT125 source path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise RuntimeError('CT125 source bound')
    return raw


pins = types.ModuleType('_ct125_pins')
exec(compile(subject_bytes(ROOT/'pins.py'), str(ROOT/'pins.py'), 'exec'), pins.__dict__)
relative = 'spec/contract/candidates/workspace_boundary_v1/run.py'
raw = subject_bytes(REPO/relative)
if hashlib.sha256(raw).hexdigest() != pins.FILES[relative]:
    raise RuntimeError('CT125 bootstrap bytes')
boundary_launcher = types.ModuleType('_ct125_boundary_launcher')
boundary_launcher.__file__ = str(REPO/relative)
sys.modules[boundary_launcher.__name__] = boundary_launcher
exec(compile(raw, str(REPO/relative), 'exec'), boundary_launcher.__dict__)
loader = boundary_launcher.loader


def verify_sources():
    for name in ('run.py', 'pins.py', 'validate_completion.py', 'native_profile.py', 'README.md'):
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


_boundary = None


def boundary():
    global _boundary
    if _boundary is None:
        _boundary = load('_ct125_boundary', 'spec/contract/candidates/workspace_boundary_v1/validate_boundary.py',
                    {'run': boundary_launcher})
    return _boundary


def boundary_fixtures():
    return load('_ct125_boundary_fixtures', 'spec/contract/candidates/workspace_boundary_v1/tests/test_boundary.py',
                {'validate_boundary': boundary()})


def publication_launcher():
    return load('_ct125_publication_launcher', 'spec/contract/candidates/publication_v1/run.py', {})


_publication = None
_original_publication = None
_profile = None

def original_publication():
    global _original_publication
    if _original_publication is None:
        _original_publication = load('_ct125_original_publication', 'spec/contract/candidates/publication_v1/validate_publication.py',
                                     {'run': publication_launcher()})
    return _original_publication


def native_profile():
    global _profile
    if _profile is None:
        _profile = types.ModuleType('_ct125_registration_profile')
        _profile.__file__ = str(ROOT/'native_profile.py')
        exec(compile(subject_bytes(ROOT/'native_profile.py'), _profile.__file__, 'exec'), _profile.__dict__)
        if _profile.BASE_SHA != pins.FILES[_profile.BASE_PATH]:
            raise RuntimeError('CT125 qualified base pin')
    return _profile


def publication():
    global _publication
    if _publication is None:
        profile = native_profile()
        _publication = profile.build(loader.checked(REPO/profile.BASE_PATH, profile.BASE_SHA),
                                     REPO/profile.BASE_PATH, publication_launcher())
    return _publication


def original_publication_fixtures():
    return load('_ct125_original_publication_fixtures', 'spec/contract/candidates/publication_v1/tests/test_publication_contract.py',
                {'validate_publication': original_publication()})


def publication_fixtures():
    return load('_ct125_publication_fixtures', 'spec/contract/candidates/publication_v1/tests/test_publication_contract.py',
                {'validate_publication': publication()})


def blueprint_check():
    verify_sources()
    boundary_launcher.blueprint_check()
    publication_launcher().blueprint_check()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('tests',))
    parser.add_argument('--tool-root', type=Path, default=REPO/'tools/contract')
    args = parser.parse_args()
    blueprint_check()
    subject_bytes(ROOT/'tests/test_completion.py')
    name = 'spec/contract/candidates/lineage_v1/run.py'
    boundary = loader.load_checked('_ct125_tools', REPO/name, pins.FILES[name])
    python, site = boundary.verify_tools(args.tool_root)
    code = "import sys,unittest\nsys.path.extend(sys.argv[1:4])\nimport test_completion as t\nimport validate_completion as b\nb.check_source()\ndef flatten(node):\n    for item in node:\n        if isinstance(item,unittest.TestSuite):yield from flatten(item)\n        else:yield item\ntests=list(flatten(unittest.defaultTestLoader.loadTestsFromModule(t)))\nassert len(tests)==len({x.id() for x in tests})==int(sys.argv[4])>0\nprint('CT125 full unique methods=%d'%len(tests),flush=True)\nr=unittest.TextTestRunner(verbosity=2,failfast=True).run(unittest.TestSuite(tests))\nb.launcher.verify_sources()\nsys.exit(not r.wasSuccessful())\n"
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site),
                             str(ROOT), str(ROOT/'tests'), str(EXPECTED_TESTS)], cwd=REPO,
                            env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    blueprint_check()
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
