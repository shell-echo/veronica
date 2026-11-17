"""Offline r36 finite content validation; never a Scenario execution or admission."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
# Outside-selected acceptance inputs; never selected from the arriving record.
EXPECTED = {
    'blueprint_revision': 'veronica-blueprint-kernel-v1-revision-0036',
    'blueprint_digest': 'sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0',
    'trusted_authority': 'veronica-repository-owner',
    'trusted_record_id': 'fb297f3e-6f05-4ac8-9126-93cd1e49b214',
    'trusted_record_digest': 'sha256:30a62cb39f277e1319fd0f5af212981fefc6dec06b89c8263f6948521dc32048',
    'verifier_sha256': '48736a52bfc552ec01bd555c189a79d60da358138dd7c9464f99b4aa5316233c',
    'bootstrap_sha256': '075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4',
    'codec_sha256': '622326375f878d6c364b3a2b1b12bed69f28ca08fb9ff6f3041a22da1259397d',
    'schema_sha256': '863bb26b2eb454ce984a8ca8340cbbaf7771cffc7ddf6b29c353f6ff29f19db0',
    'scenario_schema_sha256': 'bbdacbb2cb4442d871dd9eb8d60ac516c5fa0b079b34edc21d1d6096235b37f7',
    'selection_sha256': '8dc2d481809be4916e3a1a1e3b271a1c5125219cf67d798e3fc77479f399d151',
    'window_sha256': '6cb5cf8a91781117c0698ca5a61d91ffdd142468c8eba17fd34632ef3d247f21',
    'helper_sha256': '2591bf504a207c4e1c39cfdf4a201b301a86bc76a43ee87c0f10f3c96b408c22',
}


def checked(path, sha=None):
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('r36 tooling path')
    with path.open('rb') as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576 or sha is not None and hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('r36 tooling drift')
    return raw


def load(name, path, sha):
    raw = checked(path, sha)
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), 'exec'), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def binding():
    # Schemas have independently frozen digests in the launcher as well as this file.
    expected = (json.dumps(EXPECTED, sort_keys=True, indent=2) + '\n').encode('ascii')
    if checked(ROOT / 'source_binding.json') != expected:
        raise ValueError('independent r36 native selection')
    for filename, key in [('branch.schema.json', 'schema_sha256'),
                          ('scenario.schema.json', 'scenario_schema_sha256')]:
        checked(ROOT / filename, EXPECTED[key])


def helpers():
    binding()
    # Reuse checked/load_checked only. Its old acceptance and binding are never called.
    return load('_r36_native_generic', REPO / 'spec/contract/source_inputs/oad_local_disposition/run.py',
                EXPECTED['helper_sha256'])


def accepted_inputs():
    binding()
    bp = REPO / 'spec/blueprint/revisions' / EXPECTED['blueprint_revision']
    verifier = load('_r36_native_accepted', bp / 'verify_revision.py', EXPECTED['verifier_sha256'])
    args = argparse.Namespace(root=str(REPO), expected_revision_id=EXPECTED['blueprint_revision'],
                              expected_blueprint_digest=EXPECTED['blueprint_digest'], require_accepted=True)
    metadata, adrs, digest = verifier.verify_candidate(args)
    trust = verifier.parse_record(checked(bp / 'ACCEPTANCE_RECORD'), metadata.revision_id, digest, adrs)
    if trust != tuple(EXPECTED[k] for k in ('trusted_authority', 'trusted_record_id', 'trusted_record_digest')):
        raise ValueError('independent r36 acceptance tuple')
    return metadata.revision_id, digest


def parent():
    binding()
    return types.SimpleNamespace(EXPECTED=EXPECTED, helpers=helpers, accepted_inputs=accepted_inputs)


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Use admitted Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, required=True)
    parser.add_argument('--suite', choices=('all', 'source', 'registration', 'read_binding', 'current_use'), default='all')
    args = parser.parse_args()
    binding()
    boot = load('_r36_native_tools', REPO / 'spec/contract/candidates/lineage_v1/run.py', EXPECTED['bootstrap_sha256'])
    python, site = boot.verify_tools(args.tool_root)
    accepted_inputs()
    code = ("import sys,unittest;sys.path.extend(sys.argv[1:3]);"
            "s=unittest.defaultTestLoader.discover(sys.argv[3],pattern=sys.argv[4]);"
            "r=unittest.TextTestRunner(verbosity=2).run(s);sys.exit(not r.wasSuccessful())")
    try:
        pattern = 'test_' + args.suite + '.py' if args.suite != 'all' else 'test_*.py'
        timeout = 240 if args.suite == 'all' else 90
        return subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(ROOT / 'tests'), pattern],
                              cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'}, timeout=timeout).returncode
    finally:
        boot.verify_tools(args.tool_root)
        accepted_inputs()


if __name__ == '__main__':
    raise SystemExit(main())
