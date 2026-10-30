"""Unissued r31 owner-local mapping candidate; offline tests only."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
HELPER_SHA = '2591bf504a207c4e1c39cfdf4a201b301a86bc76a43ee87c0f10f3c96b408c22'
EXPECTED = dict(blueprint_revision='veronica-blueprint-kernel-v1-revision-0031',
    blueprint_digest='sha256:3c61ad561a2ab32b1d4b186ef309da560bab8ce9889c5a8997cc11442331ca72',
    trusted_authority='veronica-repository-owner', trusted_record_id='d4e1bf95-ae1b-4df1-93f9-bdb94129f291',
    trusted_record_digest='sha256:35fa796a343660c034f75dd14636e9686391ce9cc1f8b4cb22402c2300904319',
    codec_sha256='622326375f878d6c364b3a2b1b12bed69f28ca08fb9ff6f3041a22da1259397d',
    bootstrap_sha256='075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4',
    verifier_sha256='a747c50c97e4a2bd6670d2b0a78a5f5b2e1d98a0897904fca08ef2338afb0891')


def helpers():
    path = REPO / 'spec/contract/source_inputs/oad_local_disposition/run.py'
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('mapping tooling path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576 or hashlib.sha256(raw).hexdigest() != HELPER_SHA:
        raise ValueError('mapping tooling drift')
    spec = importlib.util.spec_from_loader('_mapping_r31_tooling', loader=None, origin=str(path))
    module = importlib.util.module_from_spec(spec)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    binding = json.loads(module.checked(ROOT / 'source_binding.json'))
    if binding != dict(EXPECTED, tooling_sha256=HELPER_SHA) or module.binding() != EXPECTED:
        raise ValueError('independent mapping r31 selection')
    return module


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use admitted Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    helper = helpers()
    boot = helper.load_checked('_mapping_admitted_tools', REPO / 'spec/contract/candidates/lineage_v1/run.py', EXPECTED['bootstrap_sha256'])
    python, site = boot.verify_tools(args.tool_root)
    helper.accepted_inputs()
    code = ("import sys,unittest;sys.path.extend(sys.argv[1:3]);"
            "s=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py');"
            "r=unittest.TextTestRunner(verbosity=2).run(s);sys.exit(not r.wasSuccessful())")
    try:
        return subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(ROOT / 'tests')],
                              cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'}).returncode
    finally:
        boot.verify_tools(args.tool_root)
        helper.accepted_inputs()


if __name__ == '__main__':
    raise SystemExit(main())
