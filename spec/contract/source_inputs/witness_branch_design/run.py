"""Offline r34 Witness branch relations; no actual Witness or SDK execution."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
EXPECTED = {'r34_tooling_sha256': 'f86ca1071c6d433926ecbdfe4be50fe30224f0f6fd7507e55e943550b2011bec',
            'scenario_schema_sha256': '4f414203368acee447f4754053796f562b585bcc031194d9fec710e3ac1dbec3',
            'schema_sha256': 'd70179a172f775450038c789d51883528bb641f401e5071c77d744e554f8eee1'}


def checked(path, sha=None):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('Witness branch tooling path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576 or sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('Witness branch tooling drift')
    return raw


def parent():
    if checked(ROOT / 'source_binding.json') != (json.dumps(EXPECTED, sort_keys=True, indent=2) + '\n').encode('ascii'):
        raise ValueError('independent Witness branch selection')
    checked(ROOT / 'branch.schema.json', EXPECTED['schema_sha256'])
    checked(ROOT / 'scenario.schema.json', EXPECTED['scenario_schema_sha256'])
    path = REPO / 'spec/contract/source_inputs/commissioning_mandate/run.py'
    raw = checked(path, EXPECTED['r34_tooling_sha256'])
    module = types.ModuleType('_witness_branch_r34_tools')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    module.binding()
    return module


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use admitted Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    parser.add_argument('--suite', choices=('branch', 'scenario'), default='branch')
    args = parser.parse_args()
    selected = parent()
    helper = selected.helpers()
    boot = helper.load_checked('_witness_branch_admitted_tools', REPO / 'spec/contract/candidates/lineage_v1/run.py', selected.EXPECTED['bootstrap_sha256'])
    python, site = boot.verify_tools(args.tool_root)
    selected.accepted_inputs()
    code = ("import sys,unittest;sys.path.extend(sys.argv[1:3]);"
            "s=unittest.defaultTestLoader.discover(sys.argv[3],pattern=sys.argv[4]);"
            "r=unittest.TextTestRunner(verbosity=2).run(s);sys.exit(not r.wasSuccessful())")
    try:
        return subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(ROOT / 'tests'),
                               'test_' + args.suite + '.py'],
                              cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'}, timeout=60).returncode
    finally:
        boot.verify_tools(args.tool_root)
        selected.accepted_inputs()


if __name__ == '__main__':
    raise SystemExit(main())
