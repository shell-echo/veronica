import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import signal
import unittest
from unittest import mock
import zipfile

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("qualification_queries", BASE / "query_advisories.py")
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


class Response:
    status = 200
    def __init__(self, url, raw, partial=False):
        self.url, self.stream, self.partial = url, io.BytesIO(raw), partial
    def __enter__(self):
        return self
    def __exit__(self, *_):
        return False
    def geturl(self):
        return self.url
    def read(self, n):
        raw = self.stream.read(n)
        if not raw and self.partial:
            raise OSError("synthetic disconnect")
        return raw


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix=".t2t3-qualification-v1-test-", dir=BASE.parent)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / "output"
        self.output.mkdir()
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as z:
            z.writestr("sdk/Cargo.lock", b"[[package]]\n")
            z.writestr("sdk/sbom.json", b'{"components":[]}\n')
            z.writestr("sdk/native.so", b"never-extracted")
        self.wheel = stream.getvalue()
        self.sdk = {**q.SDK, "bytes":len(self.wheel), "sha256":q.sha(self.wheel)}
        self.members = {"sdk/Cargo.lock":("SDK_CARGO.lock",12,q.sha(b"[[package]]\n")),
                        "sdk/sbom.json":("SDK_SBOM.json",18,q.sha(b'{"components":[]}\n'))}
        # Derive synthetic sizes directly to avoid using any real package.
        self.members["sdk/sbom.json"] = ("SDK_SBOM.json",len(b'{"components":[]}\n'),q.sha(b'{"components":[]}\n'))
        self.metadata = {"urls":[{"filename":self.sdk["name"],"url":self.sdk["url"],
                                  "size":self.sdk["bytes"],"digests":{"sha256":self.sdk["sha256"]},"yanked":False}]}
        self.calls = []
        patcher = mock.patch.object(q, "open_public", side_effect=self.transport)
        patcher.start()
        self.addCleanup(patcher.stop)

    def transport(self, url, seconds):
        ledger = json.loads((self.output/"SOURCES.json").read_text())
        self.assertEqual(ledger["requests"][-1]["url"], url)
        self.assertEqual(ledger["requests"][-1]["state"], "attempted")
        self.calls.append(url)
        return Response(url, json.dumps(self.metadata).encode() if url==q.SDK["api"] else self.wheel)

    def run_sdk(self):
        return q.recover_sdk(self.output, self.root, self.sdk, self.members)

    def assert_cleanup(self):
        self.assertFalse(list(self.root.glob('.t2t3-qualification-v1-*')))
        self.assertTrue(json.loads((self.output/'SOURCES.json').read_text())['scratch_removed'])

    def test_success_retains_only_two_verified_metadata_files(self):
        result = self.run_sdk()
        self.assertEqual(result['state'], 'metadata-recovered-review-pending')
        self.assertEqual(self.calls, [q.SDK['api'],q.SDK['url']])
        self.assertEqual({p.name for p in self.output.iterdir()}, {'SOURCES.json','SDK_SBOM.json','SDK_CARGO.lock'})
        self.assertEqual(result['qualification'], 'not-qualified')
        self.assert_cleanup()
        with self.assertRaises(q.Stop):
            self.run_sdk()
        self.assertEqual(len(self.calls), 2)

    def test_publisher_drift_prevents_artifact_request(self):
        self.metadata['urls'][0]['yanked'] = True
        with self.assertRaisesRegex(q.Stop, 'publisher-drift'):
            self.run_sdk()
        self.assertEqual(self.calls, [q.SDK['api']])
        self.assert_cleanup()

    def test_partial_transfer_counts_received_bytes_and_cleans(self):
        original = self.transport
        def partial(url, seconds):
            if url == q.SDK['url']:
                self.calls.append(url)
                return Response(url, self.wheel[:7], partial=True)
            return original(url, seconds)
        q.open_public.side_effect = partial
        with self.assertRaises(OSError):
            self.run_sdk()
        record = json.loads((self.output/'SOURCES.json').read_text())
        self.assertEqual(record['requests'][-1]['bytes'],7)
        self.assertEqual(record['requests'][-1]['state'],'failed')
        self.assertEqual(record['state'],'terminal-failed')
        self.assert_cleanup()

    def test_digest_mismatch_prevents_zip_processing(self):
        self.wheel = self.wheel[:-1] + bytes([self.wheel[-1] ^ 1])
        with mock.patch.object(q,'selected_members') as selected:
            with self.assertRaisesRegex(q.Stop,'sdk-digest'):
                self.run_sdk()
            selected.assert_not_called()
        self.assert_cleanup()

    def test_oversize_response_is_counted_and_rejected(self):
        self.wheel += b'extra'
        with self.assertRaisesRegex(q.Stop,'response-size'):
            self.run_sdk()
        record=json.loads((self.output/'SOURCES.json').read_text())
        self.assertEqual(record['requests'][-1]['bytes'],self.sdk['bytes']+1)
        self.assert_cleanup()

    def test_no_arbitrary_zip_extraction_or_duplicate_selected_member(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr('sdk/Cargo.lock',b'[[package]]\n')
            z.writestr('sdk/Cargo.lock',b'[[package]]\n')
            z.writestr('../escape',b'never-extracted')
        path=self.root/'test.zip';path.write_bytes(stream.getvalue())
        with self.assertRaisesRegex(q.Stop,'metadata-member-count'):
            q.selected_members(path,self.members)
        self.assertFalse((self.root.parent/'escape').exists())

    def test_metadata_member_hash_and_size_fail_closed(self):
        path=self.root/'test.zip';path.write_bytes(self.wheel)
        name=next(iter(self.members));out,size,digest=self.members[name]
        for changed,error in (({name:(out,size+1,digest)},'metadata-member-shape'),
                              ({name:(out,size,'0'*64)},'metadata-member-digest')):
            with self.assertRaisesRegex(q.Stop,error):
                q.selected_members(path,changed)

    def test_unlisted_url_persistence_failure_and_redirect_never_retry(self):
        ledger=q.Ledger(self.output)
        with self.assertRaisesRegex(q.Stop,'unlisted-url'):
            q.receive(ledger,'metadata','https://example.invalid/',10,1)
        q.open_public.assert_not_called()
        with mock.patch.object(ledger,'persist',side_effect=OSError('synthetic disk failure')):
            with self.assertRaises(OSError):
                q.receive(ledger,'metadata',q.SDK['api'],10,1)
        q.open_public.assert_not_called()
        with self.assertRaisesRegex(q.Stop,'request-already-attempted'):
            q.receive(ledger,'metadata',q.SDK['api'],10,1)
        with self.assertRaisesRegex(q.Stop,'redirect-forbidden'):
            q.NoRedirect().redirect_request(None,None,302,'',{},q.SDK['url'])

    def test_deadline_and_interrupt_leave_terminal_record_and_cleanup(self):
        for error in (q.Stop('request-deadline'),KeyboardInterrupt()):
            with self.subTest(error=error):
                if (self.output/'SOURCES.json').exists():
                    (self.output/'SOURCES.json').unlink()
                q.open_public.side_effect=error
                with self.assertRaises(type(error)):
                    self.run_sdk()
                self.assert_cleanup()

    def test_no_proxy_and_source_drift_default_check(self):
        # Exercise the original function with a mocked stdlib opener only.
        with mock.patch.object(q.urllib.request,'ProxyHandler') as proxy, mock.patch.object(q.urllib.request,'build_opener'):
            q.open_public.side_effect=None
            q.open_public._mock_wraps=None
            source=(BASE/'query_advisories.py').read_text()
            import ast
            node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='open_public')
            namespace=dict(q.__dict__)
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(BASE/'query_advisories.py'),'exec'),namespace)
            namespace['open_public'](q.SDK['api'],15)
            proxy.assert_called_once_with({})

    def test_cancellation_restores_handlers_after_cleanup(self):
        before=signal.getsignal(signal.SIGTERM)
        def interrupted(*_):
            signal.raise_signal(signal.SIGTERM)
        q.open_public.side_effect=interrupted
        with self.assertRaisesRegex(q.Stop,'cancelled-signal'):
            with q.cancellation():
                self.run_sdk()
        self.assertEqual(signal.getsignal(signal.SIGTERM),before)
        self.assert_cleanup()

    def source_setup(self):
        self.run_sdk()
        for attribute, value in (("MEMBERS", self.members),
                                 ("SDK_RECEIPT_SHA", q.sha((self.output/'SOURCES.json').read_bytes()))):
            patcher=mock.patch.object(q,attribute,value);patcher.start();self.addCleanup(patcher.stop)
        self.original=json.loads((self.output/'SOURCES.json').read_text())
        self.source_calls=[]
        def transport(url, seconds):
            record=json.loads((self.output/'SOURCES.json').read_text())
            self.assertEqual(record['requests'][-1]['state'],'attempted')
            self.assertEqual(record['requests'][-1]['url'],url)
            self.source_calls.append(url)
            return Response(url,b'publisher text\n')
        q.open_public.side_effect=transport

    def test_source_one_shot_preserves_sdk_and_raw_text(self):
        self.source_setup()
        result=q.recover_sources(self.output)
        self.assertEqual(result['state'],'received-review-pending')
        record=json.loads((self.output/'SOURCES.json').read_text())
        self.assertEqual(record['requests'][:2],self.original['requests'])
        self.assertEqual(record['members'],self.original['members'])
        self.assertEqual(self.source_calls,list(q.SOURCE_URLS))
        self.assertTrue(all(x['text']=='publisher text\n' and x['sha256']==q.sha(b'publisher text\n')
                            for x in record['requests'][2:]))
        with self.assertRaises(q.Stop):q.recover_sources(self.output)
        self.assertEqual(len(self.source_calls),4)

    def test_source_partial_failure_consumes_phase_without_followups(self):
        self.source_setup()
        q.open_public.side_effect=lambda url,seconds:Response(url,b'partial',partial=True)
        with self.assertRaises(OSError):q.recover_sources(self.output)
        record=json.loads((self.output/'SOURCES.json').read_text())
        self.assertEqual(record['source_phase']['state'],'terminal-failed')
        self.assertEqual(record['requests'][-1]['bytes'],7)
        self.assertEqual(len(record['requests']),3)
        with self.assertRaises(q.Stop):q.recover_sources(self.output)

    def test_source_input_drift_and_unlisted_url_never_requests(self):
        self.source_setup()
        (self.output/'SDK_CARGO.lock').write_bytes(b'drift')
        with self.assertRaisesRegex(q.Stop,'sdk-metadata-drift'):q.recover_sources(self.output)
        self.assertEqual(self.source_calls,[])

    def test_source_invalid_utf8_remains_received_not_valid_text(self):
        self.source_setup()
        q.open_public.side_effect=lambda url,seconds:Response(url,b'\xff')
        with self.assertRaises(UnicodeDecodeError):q.recover_sources(self.output)
        record=json.loads((self.output/'SOURCES.json').read_text())
        self.assertEqual(record['source_phase']['state'],'terminal-failed')
        self.assertEqual(record['requests'][-1]['sha256'],q.sha(b'\xff'))
        self.assertNotIn('text',record['requests'][-1])


if __name__ == '__main__':
    unittest.main()
