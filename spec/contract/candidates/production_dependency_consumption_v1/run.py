#!/usr/bin/env python3
"""CT72 isolated offline launcher; reuses the exact accepted CT02 byte checks."""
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
        raise RuntimeError('CT72 input path drift')
    with path.open('rb') as source:
        data = source.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != sha:
        raise RuntimeError('CT72 input byte drift: ' + path.name)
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
    verifier = load_checked('_ct72_blueprint_verifier', BLUEPRINT / 'verify_revision.py', VERIFIER_SHA)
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
                raise RuntimeError('CT72 accepted Blueprint input rejected')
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
    parser.add_argument('mode', choices=('fixtures', 'tests', 'verify', 'boundaries'))
    args = parser.parse_args()
    if args.mode!='boundaries':
        parser.error('CT72 positive composition is blocked by the CT52/CT71 shared-policy seam; see the CT72/CT73 plans. Use boundaries for negative checks; no Pair is started.')
    boundary = load_checked('_ct72_pinned_bootstrap', ROOT.parent / 'lineage_v1/run.py', BOOTSTRAP_SHA)
    python, site = boundary.verify_tools(args.tool_root)
    blueprint_check()
    code = """import sys,time,unittest
sys.path.extend(sys.argv[1:3])
import validate_production_activation as v
with v.u.base.validation_construction_cache():
    loader=unittest.TestLoader();suite=loader.discover(sys.argv[3],pattern='test_*.py');assert not loader.errors, '\\n'.join(loader.errors)
    def cases(node):
        for child in node:
            if isinstance(child,unittest.TestSuite): yield from cases(child)
            else: yield child
    found=list(cases(suite));ids=[test.id() for test in found]
    assert len(found)==34 and len(ids)==len(set(ids)), 'missing/duplicate tests or discovery drift'
    found=[test for test in found if type(test).__name__=='PredicateTests']
    assert len(found)==10,'boundary discovery drift'
    found.sort(key=lambda t:(type(t).__name__=='ActualConsumptionTests',t.id()))
    class TimedResult(unittest.TextTestResult):
        def startTest(self,test):self.began=time.monotonic();super().startTest(test)
        def addFailure(self,test,error):
            super().addFailure(test,error)
            if getattr(test,'_testMethodName','').startswith('test_00_'):self.stop()
        def addError(self,test,error):
            super().addError(test,error)
            if getattr(test,'_testMethodName','').startswith('test_00_'):self.stop()
        def stopTest(self,test):
            super().stopTest(test);self.stream.writeln('ct72 method elapsed %.3fs'%(time.monotonic()-self.began))
    print('ct72 discovered 34 unique methods; running 10 boundary methods; 24 actual methods BLOCKED',file=sys.stderr,flush=True)
    result=unittest.TextTestRunner(verbosity=2,resultclass=TimedResult).run(unittest.TestSuite(found))
    good=result.wasSuccessful()
assert v.u.base._DRAFT.__dict__['check_schema'] is v.u.base._META_DESCRIPTOR
assert all(module.canonical is v.u.base._GATE_CANONICAL for module in v.u.base._CANONICAL_MODULES)
sys.exit(not good)
"""
    result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(ROOT / 'tests')],
                            cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
