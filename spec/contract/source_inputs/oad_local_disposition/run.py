"""Offline r31 local OAD disposition candidate; no protected source read or operation permission."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
EXPECTED = {'blueprint_revision': 'veronica-blueprint-kernel-v1-revision-0031', 'blueprint_digest': 'sha256:3c61ad561a2ab32b1d4b186ef309da560bab8ce9889c5a8997cc11442331ca72', 'trusted_authority': 'veronica-repository-owner', 'trusted_record_id': 'd4e1bf95-ae1b-4df1-93f9-bdb94129f291', 'trusted_record_digest': 'sha256:35fa796a343660c034f75dd14636e9686391ce9cc1f8b4cb22402c2300904319', 'codec_sha256': '622326375f878d6c364b3a2b1b12bed69f28ca08fb9ff6f3041a22da1259397d', 'bootstrap_sha256': '075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4', 'verifier_sha256': 'a747c50c97e4a2bd6670d2b0a78a5f5b2e1d98a0897904fca08ef2338afb0891'}


def checked(path, sha=None):
    path = Path(path)
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('OAD local source path')
    with path.open('rb') as source:
        raw = source.read(1048577)
    if len(raw) > 1048576 or (sha and hashlib.sha256(raw).hexdigest() != sha):
        raise ValueError('OAD local source bytes')
    return raw


def binding():
    value = json.loads(checked(ROOT / 'source_binding.json'))
    if value != EXPECTED:
        raise ValueError('exact OAD local r31 source selection')
    return value


def load_checked(name, path, sha):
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


def accepted_inputs():
    b = binding()
    bp = REPO / 'spec/blueprint/revisions' / b['blueprint_revision']
    verifier = load_checked('_oad_local_source_blueprint', bp / 'verify_revision.py', b['verifier_sha256'])
    args = argparse.Namespace(root=str(REPO), expected_revision_id=b['blueprint_revision'],
                              expected_blueprint_digest=EXPECTED['blueprint_digest'], require_accepted=True)
    metadata, adrs, digest = verifier.verify_candidate(args)
    trust = verifier.parse_record(checked(bp / 'ACCEPTANCE_RECORD'), metadata.revision_id, digest, adrs)
    if trust != tuple(EXPECTED[k] for k in ('trusted_authority', 'trusted_record_id', 'trusted_record_digest')):
        raise ValueError('accepted OAD local Blueprint trust')
    return dict(revision=metadata.revision_id, digest=digest,
                decisions=[dict(revision=a.identity, digest=a.digest) for a in adrs])


def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Run with admitted Python -I -S -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root', type=Path, default=REPO / 'tools/contract')
    args = parser.parse_args()
    b = binding()
    boot = load_checked('_oad_local_source_tools', REPO / 'spec/contract/candidates/lineage_v1/run.py', b['bootstrap_sha256'])
    python, site = boot.verify_tools(args.tool_root)
    accepted_inputs()
    code = ("import sys,unittest;sys.path.extend(sys.argv[1:3]);"
            "s=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py');"
            "r=unittest.TextTestRunner(verbosity=2).run(s);sys.exit(not r.wasSuccessful())")
    try:
        result = subprocess.run([str(python), '-I', '-S', '-B', '-c', code, str(site), str(ROOT), str(ROOT / 'tests')],
                                cwd=REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
    finally:
        boot.verify_tools(args.tool_root)
        accepted_inputs()
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
