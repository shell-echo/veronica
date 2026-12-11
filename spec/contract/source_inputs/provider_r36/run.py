import argparse,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--suite',default='all');p.parse_args()
 sys.path.insert(0,str(ROOT));raise SystemExit(subprocess.call([sys.executable,'-I','-S','-B','-c',"import sys,unittest;sys.path.insert(0,sys.argv[1]);r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover(sys.argv[1]+'/tests',pattern='test_*.py'));sys.exit(not r.wasSuccessful())",str(ROOT)]))
