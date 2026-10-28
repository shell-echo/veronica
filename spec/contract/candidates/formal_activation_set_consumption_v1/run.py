#!/usr/bin/env python3
"""CT69 isolated offline launcher; reuses the exact accepted CT02 byte checks."""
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
REVISION = 'veronica-blueprint-kernel-v1-revision-0027'
BLUEPRINT = REPO / 'spec/blueprint/revisions' / REVISION
BOOTSTRAP_SHA = '075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4'
HELPER_SHA = 'f88989b2d9451f07f8df53ecd31c89afec1b417c6e743635afd82a8c947ee228'
VERIFIER_SHA = '1d9c73add8b8bdd207fada0c8f858d0e31414ba258c6f2db9d0329dfc3a43f30'
_BLUEPRINT_CACHE = None


def _blueprint_snapshot():
    if any(path.is_symlink() for path in (BLUEPRINT, *BLUEPRINT.parents)):
        return None
    snapshot = {}
    total = 0
    for path in sorted(BLUEPRINT.rglob('*')):
        if path.is_symlink() or len(snapshot) >= 128:
            return None
        relative = str(path.relative_to(BLUEPRINT))
        if path.is_dir():
            snapshot[relative + '/'] = None
            continue
        if not path.is_file() or len(snapshot) >= 128:
            return None
        with path.open('rb') as source:
            data = source.read(1024 * 1024 + 1)
        total += len(data)
        if len(data) > 1024 * 1024 or total > 8 * 1024 * 1024:
            return None
        snapshot[relative] = data
    return (str(BLUEPRINT), str(REPO), REVISION, VERIFIER_SHA, snapshot)


def checked(path, sha):
    path = Path(os.path.abspath(path))
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise RuntimeError('CT69 input path drift')
    with path.open('rb') as source:
        data = source.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != sha:
        raise RuntimeError('CT69 input byte drift: ' + path.name)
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
    global _BLUEPRINT_CACHE
    before = _blueprint_snapshot()
    if before is not None and before == _BLUEPRINT_CACHE:
        return
    verifier = load_checked('_ct69_blueprint_verifier', BLUEPRINT / 'verify_revision.py', VERIFIER_SHA)
    argv = sys.argv
    try:
        sys.argv = [str(BLUEPRINT / 'verify_revision.py'), '--root', str(REPO),
                    '--expected-revision-id', REVISION, '--expected-blueprint-digest',
                    'sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
                    '--require-accepted', '--trusted-authority-id', 'veronica-repository-owner',
                    '--trusted-record-id', 'aa65ed48-1462-4711-990a-7f85ee1ee00a',
                    '--trusted-record-digest', 'sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895']
        with contextlib.redirect_stdout(io.StringIO()):
            if verifier.main() != 0:
                raise RuntimeError('CT69 accepted Blueprint input rejected')
    finally:
        sys.argv = argv
    after = _blueprint_snapshot()
    if before is not None and before == after:
        _BLUEPRINT_CACHE = after


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use trusted host Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    parser.add_argument('mode', choices=('fixtures', 'tests', 'verify'))
    args = parser.parse_args()
    boundary = load_checked('_ct69_pinned_bootstrap', ROOT.parent / 'lineage_v1/run.py', BOOTSTRAP_SHA)
    python, site = boundary.verify_tools(args.tool_root)
    blueprint_check()
    code = """import sys,unittest
sys.path.extend(sys.argv[1:3])
import validate_formal_set as v
with v.validation_construction_cache():
    mode=sys.argv[4]
    suite=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_consumption.py' if mode=='fixtures' else 'test_*.py')
    def cases(node):
        for child in node:
            if isinstance(child,unittest.TestSuite):
                yield from cases(child)
            else:
                yield child
    found=list(cases(suite))
    ids=[test.id() for test in found]
    assert len(ids)==len(set(ids)), 'duplicate tests'
    assert len(ids)==(3 if mode=='fixtures' else 49), 'test discovery drift'
    if mode=='verify':
        groups={name:[test for test in found if test.__class__.__module__==name] for name in ('test_boundaries','test_pure_work','test_reconstruction','test_schema_construction','test_consumption')}
        assert [len(group) for group in groups.values()]==[21,5,9,11,3], 'test group drift'
        ordered=[test for group in groups.values() for test in group]
        assert len(ordered)==len(ids) and {test.id() for test in ordered}==set(ids), 'tests omitted'
        suite=unittest.TestSuite(ordered)
    print('CT69 suite:',mode,'unique methods:',len(ids),flush=True)
    result=unittest.TextTestRunner(verbosity=2,failfast=True).run(suite)
    if result.wasSuccessful():
        assert result.testsRun==len(ids) and not result.skipped, 'tests not executed'
    print('CT69 schema-definition checks:',v._SCHEMA_STATS,flush=True)
    print('CT69 canonical encodings:',v._CANONICAL_STATS,flush=True)
assert v._DRAFT.__dict__['check_schema'] is v._META_DESCRIPTOR,'schema adapter not restored'
assert all(module.canonical is v._GATE_CANONICAL for module in v._CANONICAL_MODULES),'canonical adapter not restored'
sys.exit(not result.wasSuccessful())
"""
    tail = [str(ROOT / 'tests'), args.mode]
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), *tail],
                            cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
