"""Admitted offline r34 classification-content tests. No source read or action."""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
OPERATION = REPO / 'spec/contract/source_inputs/operation_payload_binding'
EXPECTED = {'operation_files_sha256': {'binding.py': '2087eb623e3bd2b15ea350ef86040aad921ab88d22da270e43599f69874a5b39', 'protocol.schema.json': 'b8ad621f62de62b6d5a8702d98d340fb515c5a5bca4429514ba6e01a6f3d1ebf', 'run.py': '49eb40299315beecb0221c3ee900ea76235558cab450b948d2b0b797f3536ffd', 'source_binding.json': '6480a2c8459c3ecb7061e94a851b10b15019e18981b852221b5beec16d848a43', 'tests/test_binding.py': 'fa2aaa2bc703390035feab1daf85891de5fc5b65406b494825bd38135f0f9622', 'tests/test_handling.py': '2aba58c87f8d245bf9b921536c139963a8c9a0315f16ec4c54a723da6cba3d54'}, 'schema_sha256': 'dce19ade4c1f8b78ac2dbb90104dd797416639fa4d96d9b8adc7e31a8c7e32ef'}


def checked(path, sha=None):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('classification tooling path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576 or sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('classification tooling drift')
    return raw


def parent():
    if checked(ROOT / 'source_binding.json') != (json.dumps(EXPECTED, sort_keys=True, indent=2) + '\n').encode('ascii'):
        raise ValueError('independent classification input selection')
    checked(ROOT / 'protocol.schema.json', EXPECTED['schema_sha256'])
    for name, sha in EXPECTED['operation_files_sha256'].items():
        checked(OPERATION / name, sha)
    path = OPERATION / 'run.py'
    module = types.ModuleType('_classification_operation_launcher')
    module.__file__ = str(path)
    exec(compile(checked(path, EXPECTED['operation_files_sha256']['run.py']), str(path), 'exec'), module.__dict__)
    module.parent()
    return module


@lru_cache(maxsize=1)
def backend():
    selected = parent()
    helper = selected.parent().helpers()
    return helper.load_checked('_classification_original_operation', OPERATION / 'binding.py',
                               EXPECTED['operation_files_sha256']['binding.py'])


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use admitted Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    selected = parent().parent()
    helper = selected.helpers()
    boot = helper.load_checked('_classification_admitted_tools', REPO / 'spec/contract/candidates/lineage_v1/run.py',
                               selected.EXPECTED['bootstrap_sha256'])
    python, site = boot.verify_tools(args.tool_root)
    selected.accepted_inputs()
    code = ("import sys,unittest;sys.path.extend(sys.argv[1:5]);"
            "s=unittest.defaultTestLoader.discover(sys.argv[5],pattern='test_*.py');"
            "r=unittest.TextTestRunner(verbosity=2).run(s);sys.exit(not r.wasSuccessful())")
    try:
        return subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT),
                               str(OPERATION), str(OPERATION / 'tests'), str(ROOT / 'tests')],
                              cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'}, timeout=60).returncode
    finally:
        boot.verify_tools(args.tool_root)
        selected.accepted_inputs()
        parent()


if __name__ == '__main__':
    raise SystemExit(main())
