#!/usr/bin/env python3
"""CT74 exact measurement only; preserve the original CT72 capacity refusal."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use host Python -I -S -B')
import argparse
import hashlib
import importlib.util
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[3]

def checked(path,sha):
    if not path.is_file() or any(p.is_symlink() for p in (path,*path.parents)):
        raise RuntimeError('CT74 diagnostic input path')
    data=path.read_bytes()
    if len(data)>1048576 or hashlib.sha256(data).hexdigest()!=sha:
        raise RuntimeError('CT74 diagnostic input drift: '+path.name)
    return data

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-root',type=Path,default=REPO/'tools/contract')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    table={};exec(compile((ROOT/'diagnostic_pins.py').read_bytes(),str(ROOT/'diagnostic_pins.py'),'exec'),table)
    for name,sha in table['INPUTS'].items():checked(ROOT.parent/name,sha)
    source=ROOT.parent/'production_dependency_consumption_v1'
    spec=importlib.util.spec_from_file_location('_ct74_diagnostic_launcher',source/'run.py')
    launcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(launcher)
    boundary=launcher.load_checked('_ct74_admitted_bootstrap',source.parent/'lineage_v1/run.py',launcher.BOOTSTRAP_SHA)
    python,site=boundary.verify_tools(args.tool_root);launcher.blueprint_check()
    out=Path(args.out.absolute())
    if '..' in args.out.parts or not out.is_relative_to(REPO/'plans/contract_foundation/.checks') or not out.name.startswith('ct74-'):
        raise RuntimeError('CT74 diagnostic output must be an owned ct74-* evidence directory')
    if any(p.is_symlink() for p in (out,*out.parents)) or out.exists():
        raise RuntimeError('CT74 diagnostic output already exists or crosses a symlink')
    out.mkdir()
    code="""import sys
sys.path.extend(sys.argv[1:5])
import measure
sys.exit(measure.main(sys.argv[5]))
"""
    result=subprocess.run([str(python),'-I','-S','-B','-c',code,str(site),str(source),str(source/'tests'),str(ROOT),str(out)],
        cwd=REPO,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'})
    for name,sha in table['INPUTS'].items():checked(ROOT.parent/name,sha)
    boundary.verify_tools(args.tool_root)
    return result.returncode

if __name__=='__main__':sys.exit(main())
