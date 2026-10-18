#!/usr/bin/env python3
"""CT74 cheap measurement checks or retained-capture audit; never builds a Pair."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use host Python -I -S -B')
import argparse
import hashlib
from pathlib import Path
import subprocess
import types

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[3]


def read_source(path,expected=None):
    if not path.is_file() or any(p.is_symlink() for p in (path,*path.parents)):
        raise RuntimeError('CT74 source path')
    with path.open('rb') as source:data=source.read(1048577)
    if len(data)>1048576 or expected is not None and hashlib.sha256(data).hexdigest()!=expected:
        raise RuntimeError('CT74 source drift')
    return data


def load(name,path,expected=None):
    data=read_source(path,expected)
    result=types.ModuleType(name);result.__file__=str(path)
    exec(compile(data,str(path),'exec'),result.__dict__)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('tests','measurement-tests','audit'))
    parser.add_argument('--tool-root',type=Path,default=REPO/'tools/contract')
    parser.add_argument('--capture',type=Path)
    args=parser.parse_args()
    if (args.mode=='audit')!=(args.capture is not None):parser.error('audit requires --capture; tests takes no capture')
    source=ROOT.parent/'production_dependency_consumption_v1'
    table={};diagnostic=None
    if args.mode!='tests':
        diagnostic=load('_ct74_checked_diagnostic',ROOT/'diagnose.py')
        table=load('_ct74_diagnostic_pins',ROOT/'diagnostic_pins.py').INPUTS
        for name,sha in table.items():diagnostic.checked(ROOT.parent/name,sha)
    admitted=ROOT.parent/'shared_evidence_group_v1/run.py'
    accepted_sha='cb1d6fb3f11c5a71bc0eda57e15b7339acecd1be78be12421394fcca8014967b'
    launcher=load('_ct74_accepted_launcher',admitted,accepted_sha)
    boundary=launcher.load_checked('_ct74_checks_bootstrap',source.parent/'lineage_v1/run.py',launcher.BOOTSTRAP_SHA)
    python,site=boundary.verify_tools(args.tool_root);launcher.blueprint_check()
    code="""import sys,json,time,unittest
sys.path.extend([sys.argv[1],sys.argv[4]] if sys.argv[5]=='tests' else sys.argv[1:5])
if sys.argv[5]=='tests':
    import test_codec
    suite=unittest.defaultTestLoader.loadTestsFromModule(test_codec)
    found=[test for group in suite for test in group]
    assert len(found)==26 and len({test.id() for test in found})==26
    heavy={'test_complete_actual_third_observation_roundtrip','test_near_expansion_limit_cpu_rss_and_alias_isolation'}
    found.sort(key=lambda test:(test._testMethodName in heavy,test.id()))
    class Timed(unittest.TextTestResult):
        def startTest(self,test):self.began=time.monotonic();super().startTest(test)
        def stopTest(self,test):super().stopTest(test);self.stream.writeln('ct74 method elapsed %.3fs'%(time.monotonic()-self.began))
    good=unittest.TextTestRunner(verbosity=2,failfast=True,resultclass=Timed).run(unittest.TestSuite(found)).wasSuccessful()
else:
    import measure
    if sys.argv[5]=='measurement-tests':
        import test_measurement
        suite=unittest.defaultTestLoader.loadTestsFromModule(test_measurement)
        assert suite.countTestCases()==6 and len({test.id() for group in suite for test in group})==6
        good=unittest.TextTestRunner(verbosity=2,failfast=True).run(suite).wasSuccessful()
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
    read_source(admitted,accepted_sha)
    boundary.verify_tools(args.tool_root)
    return result.returncode


if __name__=='__main__':sys.exit(main())
