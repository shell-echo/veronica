import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import time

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
        self.assertEqual(result,{key:True for key in ('file_read_denied','file_write_denied','public_connect_denied','child_exec_denied','listener_denied','unlisted_native_mapping_denied')})

    def test_local_account_exception_preserves_other_denials(self):
        result=run.sandbox_check(self.ps,self.root,account_lookup=True)
        self.assertTrue(all(result.values()))
        self.assertEqual(len(result),6)

    def test_current_uid_requires_exact_local_account_exception(self):
        runtime=control.HOST_PYTHON.parent.parent.parent
        state=self.root/'account';state.mkdir()
        code='import os,pwd; p=pwd.getpwuid(os.getuid()); assert p.pw_uid==os.getuid() and p.pw_name; print("current-uid-ok")'
        for enabled in (False,True):
            pol=control.policy(control.HOST_PYTHON,[runtime],state,network=False,account_lookup=enabled)
            child=self.ps.start([control.HOST_PYTHON,'-I','-S','-B','-c',code],policy_text=pol,state=state)
            if enabled:
                self.assertEqual(self.ps.collect(child).strip(),'current-uid-ok')
            else:
                with self.assertRaisesRegex(RuntimeError,'getpwuid.*uid not found'):
                    self.ps.collect(child)

    def test_recovery_is_locked_and_consumed_attempt_refuses(self):
        with self.assertRaisesRegex(RuntimeError,'already consumed'):
            run.recovery_directory('metadata-ancestor')
        with self.assertRaisesRegex(RuntimeError,'already consumed'):
            run.recovery_directory('local-account')
        with patch.object(run,'HERE',self.root):
            prior=self.root/'attempts/metadata-ancestor';prior.mkdir(parents=True)
            (prior/'RESULT.json').write_bytes((HERE/'attempts/metadata-ancestor/RESULT.json').read_bytes())
            self.assertEqual(run.recovery_directory('local-account'),self.root/'attempts/local-account')
            next_dir=self.root/'attempts/local-account';next_dir.mkdir()
            (next_dir/'START.json').write_text('{}')
            with self.assertRaisesRegex(RuntimeError,'already consumed'):
                run.recovery_directory('local-account')
        with patch.dict(run.RECOVERIES,{'local-account':('attempts/metadata-ancestor/RESULT.json','0'*64)}):
            with self.assertRaisesRegex(RuntimeError,'predecessor digest mismatch'):
                run.recovery_directory('local-account')
        with self.assertRaises(KeyError):run.recovery_directory('automatic-retry')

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
        fresh=self.root/'unit-START.json'
        with patch.object(run,'START',fresh), self.assertRaisesRegex(ValueError,'reviewed candidate'):
            run.execute('0'*64)
        self.assertFalse(fresh.exists())

    def test_resource_total_includes_controller_and_helper(self):
        child=self.ps.start([sys.executable,'-I','-S','-B','-c','import time;time.sleep(.4)'],role='observer')
        with patch.object(self.ps,'resident',return_value=3<<30):
            self.ps.tick()
        self.assertGreaterEqual(self.ps.stats['peak_rss'],3<<30)
        self.assertEqual(self.ps.roles[child.pid],'observer')

    def test_delayed_worker_readiness_is_observed(self):
        child=self.ps.start([sys.executable,'-I','-S','-B','-c',
            'import time,json;time.sleep(.2);print(json.dumps(dict(worker="ready",version=1)),flush=True);time.sleep(2)'])
        value=self.ps.ready(child,{'worker':'ready','version':1},2)
        self.assertEqual(value['pid'],child.pid)

    def test_wrong_worker_ready_is_rejected(self):
        child=self.ps.start([sys.executable,'-I','-S','-B','-c',
            'import time;print("{}",flush=True);time.sleep(2)'])
        with self.assertRaisesRegex(RuntimeError,'unexpected worker'):
            self.ps.ready(child,{'worker':'ready','version':1},2)

    def test_cross_owner_server_roots_are_denied(self):
        runtime=control.HOST_PYTHON.parent.parent.parent
        for mine,theirs in (('server','owner'),('owner','server')):
            owned=self.root/mine;owned.mkdir(exist_ok=True)
            foreign=self.root/theirs;foreign.mkdir(exist_ok=True)
            canary=foreign/'db';canary.write_text('synthetic')
            script=owned/'check.py'
            script.write_text('import sys\nfor mode in ("r","w"):\n try: open(sys.argv[1],mode)\n except PermissionError: pass\n else: raise RuntimeError("cross-store access")\nprint("denied")\n')
            pol=control.policy(control.HOST_PYTHON,[runtime],owned,network=False)
            child=self.ps.start([control.HOST_PYTHON,'-I','-S','-B',script,canary],policy_text=pol,state=owned)
            self.assertEqual(self.ps.collect(child).strip(),'denied')
            self.assertEqual(canary.read_text(),'synthetic')


    def test_exact_ancestor_metadata_and_sqlite_without_content_widening(self):
        runtime=control.HOST_PYTHON.parent.parent.parent
        state=self.root/'sqlite-owned';state.mkdir()
        foreign=self.root/'foreign';foreign.write_text('synthetic')
        script=state/'check.py'
        script.write_text("import os,sqlite3,sys\nfrom pathlib import Path\nstate=Path.cwd()\nfor parent in state.parents:os.lstat(parent)\nfor target,operation in ((sys.argv[1],lambda p:open(p).read()),(sys.argv[1],os.stat),(sys.argv[1],lambda p:open(p,'w')),(str(state.parent),os.listdir)):\n try:operation(target)\n except PermissionError:pass\n else:raise RuntimeError('unrelated data exposed')\nc=sqlite3.connect('test.sqlite');c.execute('pragma journal_mode=wal');c.execute('create table x(n)');c.commit();c.close()\nprint('metadata-and-sqlite-ok')\n")
        with patch.object(control,'ancestor_metadata',return_value=''):
            old=control.policy(control.HOST_PYTHON,[runtime],state,network=False)
        child=self.ps.start([control.HOST_PYTHON,'-I','-S','-B',script,foreign],policy_text=old,state=state)
        with self.assertRaisesRegex(RuntimeError,'PermissionError'):
            self.ps.collect(child)
        corrected=control.policy(control.HOST_PYTHON,[runtime],state,network=False)
        child=self.ps.start([control.HOST_PYTHON,'-I','-S','-B',script,foreign],policy_text=corrected,state=state)
        self.assertEqual(self.ps.collect(child).strip(),'metadata-and-sqlite-ok')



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
