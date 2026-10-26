"""Offline interface tests; exact admitted tools and accepted r29, no platform run."""
import sys
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import types

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[3]
REVISION='veronica-blueprint-kernel-v1-revision-0029'
TRUST=('sha256:be66414d114b4d2f315009792727877b365959b224cb530e081a96171eec6386',
       'veronica-repository-owner','0fad3ceb-68af-46a7-8036-dcf39638f714',
       'sha256:66328ca1d2eb560ecc7c87c428104902b338b4d7d3b93495fe82445b9609aca4')

def checked(path,sha=None):
    path=Path(path)
    if any(p.is_symlink() for p in (path,*path.parents)) or not path.is_file():
        raise ValueError('source path')
    with path.open('rb') as f:data=f.read(1048577)
    if len(data)>1048576 or (sha and hashlib.sha256(data).hexdigest()!=sha):
        raise ValueError('source bytes')
    return data

def binding():
    b=json.loads(checked(ROOT/'source_binding.json'))
    if b['blueprint_revision']!=REVISION or tuple(b[k] for k in ('blueprint_digest','trusted_authority','trusted_record_id','trusted_record_digest'))!=TRUST:
        raise ValueError('exact source selection')
    return b

def load_checked(name,path,sha):
    raw=checked(path,sha);m=types.ModuleType(name);m.__file__=str(path);sys.modules[name]=m
    try:exec(compile(raw,str(path),'exec'),m.__dict__)
    except BaseException:sys.modules.pop(name,None);raise
    return m

def accepted_inputs():
    """Resolve the complete fixed Blueprint and independently trusted acceptance."""
    b=binding();bp=REPO/'spec/blueprint/revisions'/REVISION
    verifier=load_checked('_environment_source_blueprint',bp/'verify_revision.py',b['verifier_sha256'])
    args=argparse.Namespace(root=str(REPO),expected_revision_id=REVISION,
                            expected_blueprint_digest=TRUST[0],require_accepted=True)
    metadata,adrs,digest=verifier.verify_candidate(args)
    record=checked(bp/'ACCEPTANCE_RECORD')
    authority,record_id,record_digest=verifier.parse_record(record,metadata.revision_id,digest,adrs)
    if (authority,record_id,record_digest)!=TRUST[1:]:raise ValueError('accepted Blueprint trust')
    return dict(revision=metadata.revision_id,digest=digest,
                decisions=[dict(revision=a.identity,digest=a.digest) for a in adrs])

def main():
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('Run with admitted Python -I -S -B')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool-root',type=Path,default=REPO/'tools/contract');args=p.parse_args()
    b=binding();boot=load_checked('_environment_source_tools',REPO/'spec/contract/candidates/lineage_v1/run.py',b['bootstrap_sha256'])
    python,site=boot.verify_tools(args.tool_root)
    accepted_inputs()
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'}
    code="import sys,unittest;sys.path.extend(sys.argv[1:3]);suite=unittest.defaultTestLoader.discover(sys.argv[3],pattern='test_*.py');r=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(not r.wasSuccessful())"
    result=subprocess.run([str(python),'-I','-S','-B','-c',code,str(site),str(ROOT),str(ROOT/'tests')],cwd=REPO,env=env)
    boot.verify_tools(args.tool_root)
    accepted_inputs()
    return result.returncode

if __name__=='__main__':sys.exit(main())
