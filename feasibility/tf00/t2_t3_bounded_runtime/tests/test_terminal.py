import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import terminal
import control


class TerminalTests(unittest.TestCase):
    def test_real_caller_signals_at_execution_cleanup_reduction_publication(self):
        for stage in ('execution','cleanup','reduction','publication'):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory(prefix='.t2t3-bounded-signal-',dir=HERE.parent) as td:
                root=Path(td)
                ps=control.Processes(root)
                child=ps.start([sys.executable,'-I','-S','-B','-c','import time;time.sleep(10)'])
                record={'cleanup':False,'errors':[],'runs':[{'raw':'preserved'}]}
                def inject(at):
                    if at==stage:os.kill(os.getpid(),signal.SIGTERM)
                def cleanup():
                    inject('cleanup');ps.close();record['cleanup']=True
                def reduce(value):
                    inject('reduction');return {'T2':'unknown','T3':'unknown'}
                original=terminal.os.link
                def link(source,dest):
                    if Path(dest).name=='RESULT.json':inject('publication')
                    return original(source,dest)
                with terminal.Signals() as signals:
                    try:inject('execution')
                    except RuntimeError as exc:record['errors'].append(str(exc))
                    finally:signals.finalizing()
                    with patch.object(terminal.os,'link',side_effect=link):
                        terminal.finalize(record,cleanup,reduce,root/'OBSERVATION.json',root/'RESULT.json')
                self.assertIsNotNone(child.returncode)
                self.assertEqual(json.loads((root/'RESULT.json').read_text())['runs'],record['runs'])
                self.assertTrue(json.loads((root/'OBSERVATION.json').read_text())['cleanup'])

    def test_reducer_exception_preserves_raw_and_terminal_unknown(self):
        with tempfile.TemporaryDirectory(prefix='.t2t3-bounded-terminal-',dir=HERE.parent) as td:
            root=Path(td)
            record={'cleanup':True,'errors':[],'runs':[{'raw':'original'}]}
            def bad(_):raise ValueError('deliberate')
            terminal.finalize(record,lambda:None,bad,root/'RAW.json',root/'RESULT.json')
            self.assertEqual(json.loads((root/'RAW.json').read_text())['errors'],[])
            self.assertEqual(json.loads((root/'RESULT.json').read_text())['reduction']['T2'],'unknown')

    def test_short_writes_are_completed_and_existing_raw_is_never_replaced(self):
        with tempfile.TemporaryDirectory(prefix='.t2t3-bounded-terminal-',dir=HERE.parent) as td:
            path=Path(td)/'raw.json';original=os.write
            with patch.object(terminal.os,'write',side_effect=lambda fd,data:original(fd,data[:3])):
                terminal.exclusive_json(path,{'value':'preserved'})
            before=path.read_bytes()
            with self.assertRaises(FileExistsError):terminal.exclusive_json(path,{'value':'overwrite'})
            self.assertEqual(path.read_bytes(),before)

    def test_final_publication_failure_leaves_durable_raw_and_pending(self):
        with tempfile.TemporaryDirectory(prefix='.t2t3-bounded-terminal-',dir=HERE.parent) as td:
            root=Path(td);original=os.link
            def fail(source,dest):
                if Path(dest).name=='RESULT.json':raise OSError('publication injected failure')
                return original(source,dest)
            with patch.object(terminal.os,'link',side_effect=fail), self.assertRaises(OSError):
                terminal.finalize({'errors':[],'cleanup':True,'runs':[1]},lambda:None,lambda _:{},root/'RAW.json',root/'RESULT.json')
            self.assertEqual(json.loads((root/'RAW.json').read_text())['runs'],[1])
            self.assertEqual(json.loads((root/'.RESULT.json.pending').read_text())['runs'],[1])
            self.assertFalse((root/'RESULT.json').exists())


if __name__=='__main__':unittest.main()
