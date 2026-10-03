#!/usr/bin/env python3
"""CT03 isolated offline launcher; reuses the exact accepted CT02 byte checks."""
import sys
if __name__ == '__main__' and not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use trusted host Python -I -S -B')
import argparse
import contextlib
import hashlib
import io
import os
from pathlib import Path
import subprocess
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
REVISION = 'veronica-blueprint-kernel-v1-revision-0026'
BLUEPRINT = REPO / 'spec/blueprint/revisions' / REVISION
BOOTSTRAP_SHA = '075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4'
HELPER_SHA = 'f88989b2d9451f07f8df53ecd31c89afec1b417c6e743635afd82a8c947ee228'
VERIFIER_SHA = '9c7f4585ffe334e99bdf8aea0c2198588e41aeecf770b311951a7bbb80ea6745'


def checked(path, sha):
    path = Path(os.path.abspath(path))
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT03 input path drift')
    with path.open('rb') as source:
        data = source.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != sha:
        raise RuntimeError('CT03 input byte drift: ' + path.name)
    return data


def load_checked(name, path, sha):
    data = checked(path, sha)
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(data, str(path), 'exec'), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def blueprint_check():
    verifier = load_checked('_ct03_blueprint_verifier', BLUEPRINT / 'verify_revision.py', VERIFIER_SHA)
    argv = sys.argv
    try:
        sys.argv = [str(BLUEPRINT / 'verify_revision.py'), '--root', str(REPO),
                    '--expected-revision-id', REVISION, '--expected-blueprint-digest',
                    'sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2',
                    '--require-accepted', '--trusted-authority-id', 'veronica-repository-owner',
                    '--trusted-record-id', 'a8edc184-1235-4ca3-b0c8-d7db8e53f2ad',
                    '--trusted-record-digest', 'sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3']
        with contextlib.redirect_stdout(io.StringIO()):
            if verifier.main() != 0:
                raise RuntimeError('CT03 accepted Blueprint input rejected')
    finally:
        sys.argv = argv


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use trusted host Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    parser.add_argument('mode', choices=('fixtures', 'tests'))
    args = parser.parse_args()
    boundary = load_checked('_ct03_pinned_bootstrap', ROOT.parent / 'lineage_v1/run.py', BOOTSTRAP_SHA)
    python, site = boundary.verify_tools(args.tool_root)
    blueprint_check()
    if args.mode == 'fixtures':
        code = "import sys,runpy;sys.path.extend(sys.argv[1:3]);script=sys.argv[3];sys.argv=[script,'--self-test'];runpy.run_path(script,run_name='__main__')"
        tail = [str(ROOT / 'validate_surface.py')]
    else:
        code = "import sys,unittest;sys.path.extend(sys.argv[1:3]);suite=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py');r=unittest.TextTestRunner().run(suite);sys.exit(not r.wasSuccessful())"
        tail = [str(ROOT / 'tests')]
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), *tail],
                            cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
