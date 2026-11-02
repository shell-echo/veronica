"""Offline r34 mandate-content candidate; never source authentication or admission."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
EXPECTED = {'blueprint_digest': 'sha256:8f5fdb3099f2f55b912b142bf433e78eacdd1dad438e22350c1bea040c11308b', 'blueprint_revision': 'veronica-blueprint-kernel-v1-revision-0034', 'bootstrap_sha256': '075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4', 'codec_sha256': '622326375f878d6c364b3a2b1b12bed69f28ca08fb9ff6f3041a22da1259397d', 'schema_sha256': 'dc1b4c68cacc2d7e2464b78e12c35d8aae5e2e423226a31f415677866ef16b9c', 'tooling_sha256': '2591bf504a207c4e1c39cfdf4a201b301a86bc76a43ee87c0f10f3c96b408c22', 'trusted_authority': 'veronica-repository-owner', 'trusted_record_digest': 'sha256:972f4badff9155177e112e05a3b95dd64172ce16caca6886f2a47d45502cf115', 'trusted_record_id': '920f1efc-16d3-4014-b0d4-10f9f3718cef', 'verifier_sha256': '4d5071dc7193eacb8b9acc1ae205bfd42af3061620a8a7635b4584bc18052ef3', 'lineage_schema_sha256': '9f96424078a02ad38c74ea54361c33608dc6177d9d4eab417c09be98b3718359', 'bp03_schema_sha256': 'ed8cb6af8d3a696b2cd659a7eb6514ae4be40b911b7fb4fb6808aaa6a1dfeb9b'}


def _bytes(path, sha=None):
    # Only the small pre-import loader is local; all payload parsing is reused.
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('mandate tooling path')
    with path.open('rb') as source:
        raw = source.read(1048577)
    if len(raw) > 1048576 or sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('mandate tooling drift')
    return raw


def binding():
    expected = (json.dumps(EXPECTED, sort_keys=True, indent=2) + '\n').encode('ascii')
    if _bytes(ROOT / 'source_binding.json') != expected:
        raise ValueError('independent mandate r34 selection')
    _bytes(ROOT / 'mandate.schema.json', EXPECTED['schema_sha256'])
    _bytes(ROOT / 'lineage_seed.schema.json', EXPECTED['lineage_schema_sha256'])
    _bytes(ROOT / 'bp03_seed.schema.json', EXPECTED['bp03_schema_sha256'])
    return dict(EXPECTED)


def helpers():
    binding()
    path = REPO / 'spec/contract/source_inputs/oad_local_disposition/run.py'
    raw = _bytes(path, EXPECTED['tooling_sha256'])
    module = types.ModuleType('_mandate_generic_tools')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    # Only checked/load_checked are reused; its r31 binding/accepted functions are not called.
    return module


def accepted_inputs():
    helper = helpers()
    bp = REPO / 'spec/blueprint/revisions' / EXPECTED['blueprint_revision']
    verifier = helper.load_checked('_mandate_r34_blueprint', bp / 'verify_revision.py', EXPECTED['verifier_sha256'])
    args = argparse.Namespace(root=str(REPO), expected_revision_id=EXPECTED['blueprint_revision'],
                              expected_blueprint_digest=EXPECTED['blueprint_digest'], require_accepted=True)
    metadata, adrs, digest = verifier.verify_candidate(args)
    trust = verifier.parse_record(helper.checked(bp / 'ACCEPTANCE_RECORD'), metadata.revision_id, digest, adrs)
    if trust != tuple(EXPECTED[k] for k in ('trusted_authority', 'trusted_record_id', 'trusted_record_digest')):
        raise ValueError('accepted mandate Blueprint trust')
    return metadata.revision_id, digest


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use admitted Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    helper = helpers()
    boot = helper.load_checked('_mandate_admitted_tools', REPO / 'spec/contract/candidates/lineage_v1/run.py', EXPECTED['bootstrap_sha256'])
    python, site = boot.verify_tools(args.tool_root)
    accepted_inputs()
    code = ("import sys,unittest;sys.path.extend(sys.argv[1:3]);"
            "s=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py');"
            "r=unittest.TextTestRunner(verbosity=2).run(s);sys.exit(not r.wasSuccessful())")
    try:
        return subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(ROOT / 'tests')],
                              cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'}, timeout=60).returncode
    finally:
        boot.verify_tools(args.tool_root)
        accepted_inputs()


if __name__ == '__main__':
    raise SystemExit(main())
