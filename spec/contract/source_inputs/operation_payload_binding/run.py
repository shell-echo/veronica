"""Admitted offline r34 payload-binding tests; no source read or operation run."""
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
EXPECTED = {'r34_tooling_sha256': 'f86ca1071c6d433926ecbdfe4be50fe30224f0f6fd7507e55e943550b2011bec', 'schema_sha256': '9c55d09f93fa834f76a7ac3ba58a262eb2a5749f1d025767c1768340a4e7694f', 'codec_files_sha256': {'run.py': '14b2448aa7cb134eca8252d157a2cca3ea3a7e394583222400b3d50a2291c2cc', 'source_binding.json': '7903c749afe31981d947c233ca2c6fdb57b3921c37925686d50d86cb9ea30223', 'protocol.schema.json': '0a7a5d42c51d0b419e122bf33c7063a1c5a945289efbff00d4d0dd88fe4289f6', 'commercial_projection_read.schema.json': 'f20dfce5658a5662da77842841f37318586682dc67038637e1d43d4623b77c6b', 'grant_read.py': 'c54240f9ba1007ec6733e2afb3c7c476a0f499617bd9050b8ad26eca1a084fff', 'grant_content.py': 'b6945e552bb0d20bdcee53bbe40d0cb7368ed5ac132e948e142a2685bdc4d168', 'grant_values.py': 'd046696db11a8fb5eab281009096cbd7eb520abdeca6fce0f7cd9a030e7cf871', 'grant_proposal.py': '6811e20b8518ef3005773bc3e4e96dd55025886e8b2f22a979539e02f186fa74', 'parent_read.py': '53d47cd7ef3829c91ef2dfa1821edd9559c4c491b365989c7904bd8e09685a55', 'parent_content.py': '8058bced0826ec22ae30671239f53afed0d0e882114fc229950fcac47d192a63', 'spawn_authorization_read.py': '5cea58daf6e2d868cbb6d83c3a378dfcdee036c0e9110eb6d028318d16f95391', 'spawn_authorization_content.py': '87ce7478fbf23bd72d543bccfa9e142ac09e597505a895a4ab2978de5a89ce43', 'commercial_grant.py': '2b56401a704440c77581f3b303532260014499a1fe87fc86db834405feea14d4', 'commercial_projection_read.py': 'b71d418e8c14c4085af43a6eed3a646abef60954374e76cbced105885d86068d', 'projection_handling.py': 'a0520217424e2ef75a372fee69fdf99e9c31ade6090eb779a76ec7a50b39a2c8', 'projection_read_authorization.py': 'cc9292a8de4c347a5fff66d114aeb891ced3d1a8d453c5959bf53e3d3df0ba64'}}


def checked(path, sha=None):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('payload binding tooling path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576 or sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('payload binding tooling drift')
    return raw


def parent():
    if checked(ROOT / 'source_binding.json') != (json.dumps(EXPECTED, sort_keys=True, indent=2) + '\n').encode('ascii'):
        raise ValueError('independent payload binding selection')
    checked(ROOT / 'protocol.schema.json', EXPECTED['schema_sha256'])
    for name, sha in EXPECTED['codec_files_sha256'].items():
        checked(REPO / 'spec/contract/source_inputs/capability_grant' / name, sha)
    path = REPO / 'spec/contract/source_inputs/commissioning_mandate/run.py'
    module = types.ModuleType('_operation_payload_r34_tools')
    module.__file__ = str(path)
    exec(compile(checked(path, EXPECTED['r34_tooling_sha256']), str(path), 'exec'), module.__dict__)
    module.binding()
    return module


@lru_cache(maxsize=1)
def backend():
    selected = parent()
    helper = selected.helpers()
    path = REPO / 'spec/contract/source_inputs/capability_grant/grant_read.py'
    # Only its fixed content codecs are used. Its old accepted_inputs/main are not called.
    return helper.load_checked('_operation_payload_native_codec', path, EXPECTED['codec_files_sha256']['grant_read.py'])


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use admitted Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    selected = parent()
    helper = selected.helpers()
    boot = helper.load_checked('_operation_payload_admitted_tools', REPO / 'spec/contract/candidates/lineage_v1/run.py', selected.EXPECTED['bootstrap_sha256'])
    python, site = boot.verify_tools(args.tool_root)
    selected.accepted_inputs()
    code = ("import sys,unittest;sys.path.extend(sys.argv[1:3]);"
            "s=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py');"
            "r=unittest.TextTestRunner(verbosity=2).run(s);sys.exit(not r.wasSuccessful())")
    try:
        return subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(ROOT / 'tests')],
                              cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'}, timeout=60).returncode
    finally:
        boot.verify_tools(args.tool_root)
        selected.accepted_inputs()
        parent()


if __name__ == '__main__':
    raise SystemExit(main())
