#!/usr/bin/env python3
"""CT05 isolated launcher; exact CT03/CT02 bootstrap and accepted Blueprint reuse."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use trusted host Python -I -S -B')
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
LAUNCHER_SHA = 'c345ea04a1f02d1fd64823087c7336f1a5637c6c63866d044ee4bda726b81af9'


def load_bootstrap():
    path = ROOT.parent / 'surface_v1/run.py'
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT05 bootstrap path drift')
    with path.open('rb') as source:
        data = source.read(65537)
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != LAUNCHER_SHA:
        raise RuntimeError('CT05 bootstrap byte drift')
    module = types.ModuleType('_ct05_checked_launcher')
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


bootstrap = load_bootstrap()
checked, load_checked = bootstrap.checked, bootstrap.load_checked
BLUEPRINT, REVISION = bootstrap.BLUEPRINT, bootstrap.REVISION
HELPER_SHA = bootstrap.HELPER_SHA


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    parser.add_argument('mode', choices=('fixtures', 'tests'))
    args = parser.parse_args()
    boundary = load_checked('_ct05_tool_boundary', ROOT.parent / 'lineage_v1/run.py', bootstrap.BOOTSTRAP_SHA)
    python, site = boundary.verify_tools(args.tool_root)
    bootstrap.blueprint_check()
    if args.mode == 'fixtures':
        code = "import sys,runpy;sys.path.extend(sys.argv[1:3]);s=sys.argv[3];sys.argv=[s,'--self-test'];runpy.run_path(s,run_name='__main__')"
        tail = ROOT / 'validate_applicability.py'
    else:
        code = "import sys,unittest;sys.path.extend(sys.argv[1:3]);s=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py');r=unittest.TextTestRunner().run(s);sys.exit(not r.wasSuccessful())"
        tail = ROOT / 'tests'
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(tail)],
                            cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
