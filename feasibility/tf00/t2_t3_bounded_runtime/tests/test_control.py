import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import control
import run
import cases
import model


class ProcessControls(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='.t2t3-bounded-control-',dir=HERE.parent)
        self.root=Path(self.temp.name).resolve()
        self.ps=control.Processes(self.root,seconds=20)

    def tearDown(self):
        self.ps.close()
        self.temp.cleanup()

    def test_actual_sandbox_denials(self):
        result=run.sandbox_check(self.ps,self.root)
        self.assertEqual(result,{'file_read_denied':True,'public_connect_denied':True,'child_exec_denied':True})

    def test_timeout_retains_and_reaps_owned_child(self):
        p=self.ps.start([sys.executable,'-I','-S','-B','-c','import time;time.sleep(10)'])
        with self.assertRaises(TimeoutError):
            self.ps.collect(p,.2)
        self.ps.stop(p)
        self.assertIsNotNone(p.returncode)

    def test_output_flood_fails_closed(self):
        p=self.ps.start([sys.executable,'-I','-S','-B','-c',"import os;os.write(1,b'x'*(2<<20))"])
        with self.assertRaisesRegex(RuntimeError,'output cap'):
            self.ps.collect(p,5)
        self.ps.stop(p)
        self.assertIsNotNone(p.returncode)

    def test_early_child_failure_is_not_success(self):
        p=self.ps.start([sys.executable,'-I','-S','-B','-c','raise SystemExit(7)'])
        with self.assertRaisesRegex(RuntimeError,'exit 7'):
            self.ps.collect(p,5)

    def test_unsafe_sandbox_literal_rejected(self):
        for p in ('relative','/tmp/a"b','/tmp/a\nb','/tmp/a\\b'):
            with self.assertRaises(ValueError):control.literal(p)

    def test_review_mismatch_cannot_claim_execution(self):
        self.assertFalse(run.START.exists())
        with self.assertRaisesRegex(ValueError,'reviewed candidate'):
            run.execute('0'*64)
        self.assertFalse(run.START.exists())


class ReferenceMatrix(unittest.TestCase):
    def test_all_23_locked_oracles(self):
        with tempfile.TemporaryDirectory(prefix='.t2t3-bounded-matrix-',dir=HERE.parent) as td:
            store=model.Store(Path(td)/'state.sqlite')
            try:
                manifest=json.loads((HERE.parent/'t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json').read_text())
                total=0
                for hypothesis in ('T2','T3'):
                    for index,name in enumerate(manifest['hypotheses'][hypothesis]['fixtures']):
                        with self.subTest(hypothesis=hypothesis,fixture=name):
                            adapter=cases.Reference(store,hypothesis+str(index),hypothesis)
                            (cases.t2 if hypothesis=='T2' else cases.t3)(name,adapter)
                            total+=1
                self.assertEqual(total,23)
            finally:
                store.close()

    def test_checkpoint_rejects_framework_fields(self):
        with tempfile.TemporaryDirectory(prefix='.t2t3-bounded-model-',dir=HERE.parent) as td:
            store=model.Store(Path(td)/'state.sqlite')
            try:
                with self.assertRaisesRegex(ValueError,'field set'):
                    store.create('bad','T2',dict(model.initial('T2'),temporal_history='private'))
            finally:
                store.close()


if __name__=='__main__':unittest.main()
