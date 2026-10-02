import asyncio
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import import_boundary
import polling
import artifacts


class Boundaries(unittest.TestCase):
    def test_injected_loader_and_search_environment_is_rejected(self):
        for key in ('PYTHONPATH','DYLD_LIBRARY_PATH','DYLD_INSERT_LIBRARIES','TEMPORAL_ADDRESS','OTEL_CONFIG','https_proxy'):
            with self.assertRaisesRegex(RuntimeError,'ambient'):
                import_boundary.validate_environment({key:'/unlisted'})

    def test_import_search_and_native_path_injection_are_rejected(self):
        with patch.object(sys,'path',[str(HERE)]):
            audit=import_boundary.audit_guard([HERE])
            with self.assertRaises(PermissionError):audit('import',('unlisted','/unlisted/library.so'))
            with self.assertRaises(PermissionError):audit('import',('pip._vendor',None))
            with self.assertRaises(PermissionError):audit('ctypes.dlopen',('/usr/lib/libSystem.B.dylib',))
            sys.path.append('/injected')
            with self.assertRaisesRegex(PermissionError,'search path'):audit('import',('x',None))

    def test_actual_inspected_projection_has_no_pip_or_tcl(self):
        scan=artifacts.evidence()['scan'][0]
        included=[x['path'] for x in scan['manifest'] if artifacts.runtime_member(0,x)]
        self.assertGreater(len(included),100)
        self.assertTrue(any('encodings/__init__.py' in p for p in included))
        self.assertFalse(any('site-packages' in p or 'ensurepip' in p or 'tkinter' in p or 'libtcl' in p for p in included))
        self.assertTrue(any('pip/_vendor' in x['path'] for x in scan['manifest']))


class Polling(unittest.IsolatedAsyncioTestCase):
    async def test_inflight_query_failure_during_replacement_then_success(self):
        calls=[]
        async def query(timeout):
            calls.append(timeout)
            if len(calls)==1:raise ConnectionError('worker died while query in flight')
            if len(calls)==2:return {} # replacement ready, recovery still pending
            return {'id':{'receipt':'recovered'}}
        result=await polling.receipt(query,'id',lambda e:isinstance(e,ConnectionError),1)
        self.assertEqual(result,{'receipt':'recovered'})
        self.assertEqual(len(calls),3)

    async def test_exact_cancelled_timeout_is_observed_then_recovers(self):
        observations=[];calls=[]
        async def query(timeout):
            calls.append(timeout)
            if len(calls)==1:raise RuntimeError('Timeout expired')
            return {'id':{'receipt':'recovered'}}
        value=await polling.receipt(query,'id',lambda exc:polling.query_transient(1,str(exc),b''),
                                    seconds=1,observations=observations)
        self.assertEqual(value,{'receipt':'recovered'})
        self.assertEqual(observations,[{'classification':'cancelled-transport-timeout','attempt':1}])
        self.assertEqual(len(calls),2)

    async def test_other_cancelled_errors_and_task_cancellation_propagate(self):
        for status,message,details in ((1,'caller cancelled',b''),(1,'Timeout expired',b'detail'),
                                       (2,'Timeout expired',b''),(7,'Timeout expired',b'')):
            self.assertIsNone(polling.query_transient(status,message,details))
        async def query(timeout):raise asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await polling.receipt(query,'id',lambda exc:True,seconds=1)

    async def test_exact_timeout_never_recovers_is_still_bounded(self):
        async def query(timeout):raise RuntimeError('Timeout expired')
        with self.assertRaisesRegex(TimeoutError,'receipt deadline'):
            await polling.receipt(query,'id',lambda exc:polling.query_transient(1,str(exc),b''),seconds=.12)

    async def test_nontransient_rejection_is_preserved(self):
        async def query(timeout):raise PermissionError('identity rejected')
        with self.assertRaisesRegex(PermissionError,'identity'):
            await polling.receipt(query,'id',lambda e:isinstance(e,ConnectionError),1)

    async def test_replacement_never_recovers_exhausts_fixed_deadline(self):
        async def query(timeout):raise ConnectionError('unavailable')
        with self.assertRaises(TimeoutError):
            await polling.receipt(query,'id',lambda e:isinstance(e,ConnectionError),.12)


if __name__=='__main__':unittest.main()
