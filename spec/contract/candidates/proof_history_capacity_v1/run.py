#!/usr/bin/env python3
"""CT74 cheap measurement checks or retained-capture audit; never builds a Pair."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use host Python -I -S -B')
import argparse
import importlib.util
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[3]


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('tests','audit'))
    parser.add_argument('--tool-root',type=Path,default=REPO/'tools/contract')
    parser.add_argument('--capture',type=Path)
    args=parser.parse_args()
    if (args.mode=='audit')!=(args.capture is not None):parser.error('audit requires --capture; tests takes no capture')
    diagnostic=load('_ct74_checked_diagnostic',ROOT/'diagnose.py')
    table=load('_ct74_diagnostic_pins',ROOT/'diagnostic_pins.py').INPUTS
    for name,sha in table.items():diagnostic.checked(ROOT.parent/name,sha)
    source=ROOT.parent/'production_dependency_consumption_v1'
    launcher=load('_ct74_source_launcher',source/'run.py')
    boundary=launcher.load_checked('_ct74_checks_bootstrap',source.parent/'lineage_v1/run.py',launcher.BOOTSTRAP_SHA)
    python,site=boundary.verify_tools(args.tool_root);launcher.blueprint_check()
    code="""import sys,json,unittest
sys.path.extend(sys.argv[1:5])
import measure
if sys.argv[5]=='tests':
    import test_measurement
    suite=unittest.defaultTestLoader.loadTestsFromModule(test_measurement)
    assert suite.countTestCases()==6 and len({test.id() for group in suite for test in group})==6
    good=unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
else:
    import audit_capture
    print(json.dumps(audit_capture.audit(sys.argv[6]),sort_keys=True),flush=True)
    good=True
assert measure.v.u.base._DRAFT.__dict__['check_schema'] is measure.v.u.base._META_DESCRIPTOR
assert all(module.canonical is measure.v.u.base._GATE_CANONICAL for module in measure.v.u.base._CANONICAL_MODULES)
sys.exit(not good)
"""
    result=subprocess.run([str(python),'-I','-S','-B','-c',code,str(site),str(source),str(source/'tests'),str(ROOT),args.mode,str(args.capture.absolute()) if args.capture else ''],
        cwd=REPO,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'})
    for name,sha in table.items():diagnostic.checked(ROOT.parent/name,sha)
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__=='__main__':sys.exit(main())
