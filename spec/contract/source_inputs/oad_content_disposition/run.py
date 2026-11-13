"""Offline r34 OAD-content/local-cut composition; no disclosure or business operation."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
OPERATION = REPO / 'spec/contract/source_inputs/operation_payload_binding'
LOCAL = REPO / 'spec/contract/source_inputs/oad_local_disposition'
EXPECTED = {'files_sha256': {'spec/contract/source_inputs/operation_payload_binding/run.py': '49eb40299315beecb0221c3ee900ea76235558cab450b948d2b0b797f3536ffd', 'spec/contract/source_inputs/operation_payload_binding/source_binding.json': '6480a2c8459c3ecb7061e94a851b10b15019e18981b852221b5beec16d848a43', 'spec/contract/source_inputs/operation_payload_binding/protocol.schema.json': 'b8ad621f62de62b6d5a8702d98d340fb515c5a5bca4429514ba6e01a6f3d1ebf', 'spec/contract/source_inputs/operation_payload_binding/binding.py': '2087eb623e3bd2b15ea350ef86040aad921ab88d22da270e43599f69874a5b39', 'spec/contract/source_inputs/operation_payload_binding/tests/test_binding.py': 'fa2aaa2bc703390035feab1daf85891de5fc5b65406b494825bd38135f0f9622', 'spec/contract/source_inputs/oad_local_disposition/run.py': '2591bf504a207c4e1c39cfdf4a201b301a86bc76a43ee87c0f10f3c96b408c22', 'spec/contract/source_inputs/oad_local_disposition/source_binding.json': '3a2c9597ce5cce78c351bfb4dfc1ad262cc8093390654d566b49195364d4f6e8', 'spec/contract/source_inputs/oad_local_disposition/local.py': '115c46ffc139440bd0295f29fa769ef4a810c0b24de85bded59eed031c151104', 'spec/contract/source_inputs/oad_local_disposition/local.schema.json': '4f9dbbe7e0b3295f282b16a72c479e42e4b423a8336b2620234b02818d480205'}}


def checked(path, sha=None):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('OAD composition path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    import hashlib
    if len(raw) > 1048576 or sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('OAD composition dependency drift')
    return raw


def parent():
    if checked(ROOT / 'source_binding.json') != (json.dumps(EXPECTED, sort_keys=True, indent=2) + '\n').encode('ascii'):
        raise ValueError('independent OAD composition selection')
    for name, sha in EXPECTED['files_sha256'].items():
        checked(REPO / name, sha)
    path = OPERATION / 'run.py'
    module = types.ModuleType('_oad_content_operation_launcher')
    module.__file__ = str(path)
    exec(compile(checked(path), str(path), 'exec'), module.__dict__)
    module.parent()
    return module


@lru_cache(maxsize=1)
def backends():
    selected = parent()
    helper = selected.parent().helpers()
    def load(name, path):
        key = str(path.relative_to(REPO))
        return helper.load_checked(name, path, EXPECTED['files_sha256'][key])
    # LocalStore imports its pinned old helper/binding, never r31 acceptance/main.
    # The complete r34 accepted input is independently checked by this launcher.
    return (load('_oad_content_original_binding', OPERATION / 'binding.py'),
            load('_oad_content_original_store', LOCAL / 'local.py'))


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use admitted Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    selected = parent().parent()
    helper = selected.helpers()
    boot = helper.load_checked('_oad_content_admitted_tools', REPO / 'spec/contract/candidates/lineage_v1/run.py',
                               selected.EXPECTED['bootstrap_sha256'])
    python, site = boot.verify_tools(args.tool_root)
    selected.accepted_inputs()
    code = ("import sys,unittest;sys.path.extend(sys.argv[1:4]);"
            "s=unittest.defaultTestLoader.discover(sys.argv[4],pattern='test_*.py');"
            "r=unittest.TextTestRunner(verbosity=2).run(s);sys.exit(not r.wasSuccessful())")
    try:
        return subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT),
                               str(OPERATION), str(ROOT / 'tests')], cwd=REPO,
                              env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'}, timeout=60).returncode
    finally:
        boot.verify_tools(args.tool_root)
        selected.accepted_inputs()
        parent()


if __name__ == '__main__':
    raise SystemExit(main())
