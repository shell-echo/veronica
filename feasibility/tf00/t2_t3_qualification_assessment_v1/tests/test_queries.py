import hashlib
import base64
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


class AdvisoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='.t2t3-qualification-v1-test-',dir=BASE.parent)
        self.addCleanup(self.temp.cleanup);self.directory=Path(self.temp.name)
        (self.directory/'input.txt').write_bytes(b'input\n')
        queries=[{'id':'query-0001','component_ids':['a'],'query':{'package':{'ecosystem':'PyPI','name':'example'},'version':'1.0'}},
                 {'id':'query-0002','component_ids':['b','c'],'query':{'commit':'a'*40}}]
        self.payload=json.dumps({'queries':[x['query'] for x in queries]},sort_keys=True,separators=(',',':')).encode()
        self.inventory={'queries':queries,'input_sha256':{'input.txt':q.sha(b'input\n')},
                        'request_bytes':len(self.payload),'request_sha256':q.sha(self.payload)}
        path=self.directory/'INVENTORY.json';path.write_text(json.dumps(self.inventory)+'\n')
        for name,value in [('ROOT',self.directory),('INVENTORY_SHA',q.sha(path.read_bytes()))]:
            patcher=mock.patch.object(q,name,value);patcher.start();self.addCleanup(patcher.stop)
        self.batch={'results':[{},{}]};self.calls=[];self.details={}
        patcher=mock.patch.object(q,'open_advisory',side_effect=self.transport);patcher.start();self.addCleanup(patcher.stop)

    def transport(self,url,payload,seconds):
        record=self.record();self.assertEqual(record['requests'][-1]['state'],'attempted')
        self.assertEqual(record['requests'][-1]['url'],url);self.calls.append(url)
        if url==q.OSV_BATCH:
            self.assertEqual(payload,self.payload);body=self.batch
        else:self.assertIsNone(payload);body=self.details[url[len(q.OSV_DETAIL):]]
        return Response(url,json.dumps(body).encode())

    def record(self):return json.loads((self.directory/'ADVISORIES.json').read_text())
    def run_query(self):return q.query_advisories(self.directory)
    def vuln(self,name):return {'id':name,'modified':'2026-10-02T00:00:00Z'}

    def test_empty_results_keep_association_and_never_qualify(self):
        result=self.run_query();self.assertEqual(result['state'],'received-review-pending')
        self.assertEqual(result['qualification'],'not-qualified');self.assertEqual(result['query_results'][1]['component_ids'],['b','c'])
        raw=base64.b64decode(result['requests'][0]['body_base64']);self.assertEqual(q.sha(raw),result['requests'][0]['sha256'])
        with self.assertRaisesRegex(q.Stop,'advisory-phase-already-attempted'):self.run_query()
        self.assertEqual(self.calls,[q.OSV_BATCH])

    def test_shared_ids_get_one_sorted_detail_each(self):
        self.batch={'results':[{'vulns':[self.vuln('GHSA-z'),self.vuln('GHSA-a')]},{'vulns':[self.vuln('GHSA-z')]}]}
        self.details={i:{'id':i,'affected':[]} for i in ('GHSA-z','GHSA-a')}
        result=self.run_query();self.assertEqual(result['allowed_ids'],['GHSA-a','GHSA-z'])
        self.assertEqual(self.calls,[q.OSV_BATCH,q.OSV_DETAIL+'GHSA-a',q.OSV_DETAIL+'GHSA-z'])

    def test_inventory_and_input_drift_stop_before_socket_and_ledger(self):
        (self.directory/'input.txt').write_bytes(b'drift')
        with self.assertRaisesRegex(q.Stop,'inventory-input-drift'):self.run_query()
        self.assertFalse((self.directory/'ADVISORIES.json').exists());self.assertFalse(self.calls)
        (self.directory/'INVENTORY.json').write_bytes(b'{}')
        with self.assertRaisesRegex(q.Stop,'inventory-drift'):self.run_query()

    def test_wrong_result_count_retains_raw_and_stops_details(self):
        self.batch={'results':[{}]}
        with self.assertRaisesRegex(q.Stop,'batch-result-count'):self.run_query()
        self.assertEqual(self.record()['state'],'terminal-failed');self.assertEqual(self.calls,[q.OSV_BATCH])
        self.assertTrue(self.record()['requests'][0]['body_base64'])

    def test_pagination_preserves_ids_and_stops_without_retry(self):
        self.batch={'results':[{'vulns':[self.vuln('GHSA-a')],'next_page_token':'more'},{}]}
        result=self.run_query();self.assertEqual(result['state'],'terminal-incomplete')
        self.assertEqual(result['allowed_ids'],['GHSA-a']);self.assertEqual(self.calls,[q.OSV_BATCH])

    def test_fourteen_ids_stop_before_any_detail(self):
        self.batch={'results':[{'vulns':[self.vuln('GHSA-'+str(n)) for n in range(14)]},{}]}
        result=self.run_query();self.assertEqual(result['state'],'terminal-incomplete')
        self.assertEqual(len(result['allowed_ids']),14);self.assertEqual(self.calls,[q.OSV_BATCH])

    def test_malicious_id_never_becomes_url(self):
        self.batch={'results':[{'vulns':[self.vuln('../escape?token')]},{}]}
        with self.assertRaisesRegex(q.Stop,'vulnerability-shape'):self.run_query()
        self.assertEqual(self.calls,[q.OSV_BATCH])

    def test_wrong_detail_id_is_preserved_and_rejected(self):
        self.batch={'results':[{'vulns':[self.vuln('GHSA-a')]},{}]}
        self.details={'GHSA-a':{'id':'GHSA-other','affected':[]}}
        with self.assertRaisesRegex(q.Stop,'detail-identity'):self.run_query()
        self.assertEqual(self.record()['state'],'terminal-failed');self.assertEqual(len(self.calls),2)

    def test_partial_transfer_preserves_received_bytes_and_no_resume(self):
        q.open_advisory.side_effect=lambda url,payload,seconds:Response(url,b'partial',partial=True)
        with self.assertRaises(OSError):self.run_query()
        entry=self.record()['requests'][0];self.assertEqual(entry['bytes'],7)
        self.assertEqual(base64.b64decode(entry['body_base64']),b'partial')
        with self.assertRaises(q.Stop):self.run_query()
        self.assertEqual(q.open_advisory.call_count,1)

    def test_total_budget_and_unlisted_details_stop_before_socket(self):
        ledger=q.AdvisoryLedger(self.directory,self.inventory,self.payload)
        with self.assertRaisesRegex(q.Stop,'unlisted-detail'):q.receive_advisory(ledger,'detail',q.OSV_DETAIL+'GHSA-a')
        ledger.data['allowed_ids']=['GHSA-a'];ledger.data['requests']=[{'url':q.OSV_BATCH,'bytes':15<<20}]
        with self.assertRaisesRegex(q.Stop,'advisory-byte-budget'):q.receive_advisory(ledger,'detail',q.OSV_DETAIL+'GHSA-a')
        q.open_advisory.assert_not_called()

    def test_request_deadline_and_signal_are_terminal(self):
        def interrupted(*_):signal.raise_signal(signal.SIGTERM)
        q.open_advisory.side_effect=interrupted
        before=signal.getsignal(signal.SIGTERM)
        with self.assertRaisesRegex(q.Stop,'cancelled-signal'):
            with q.cancellation():self.run_query()
        self.assertEqual(signal.getsignal(signal.SIGTERM),before);self.assertEqual(self.record()['state'],'terminal-failed')

    def test_alarm_deadline_stops_request(self):
        def expired(*_):signal.raise_signal(signal.SIGALRM)
        q.open_advisory.side_effect=expired
        with self.assertRaisesRegex(q.Stop,'request-deadline'):self.run_query()
        self.assertEqual(self.record()['state'],'terminal-failed');self.assertEqual(signal.getitimer(signal.ITIMER_REAL),(0.0,0.0))

    def test_detail_oversize_is_counted_before_rejection(self):
        ledger=q.AdvisoryLedger(self.directory,self.inventory,self.payload)
        ledger.data['allowed_ids']=['GHSA-a']
        ledger.data['requests']=[{'url':q.OSV_BATCH,'bytes':2}]
        q.open_advisory.side_effect=lambda url,payload,seconds:Response(url,b'x'*((1<<20)+2))
        with self.assertRaisesRegex(q.Stop,'advisory-response-size'):q.receive_advisory(ledger,'detail',q.OSV_DETAIL+'GHSA-a')
        entry=self.record()['requests'][-1];self.assertEqual(entry['bytes'],(1<<20)+1)
        self.assertEqual(len(base64.b64decode(entry['body_base64'])),(1<<20)+1)

    def test_malformed_json_retains_full_response(self):
        q.open_advisory.side_effect=lambda url,payload,seconds:Response(url,b'{not-json}')
        with self.assertRaises(json.JSONDecodeError):self.run_query()
        self.assertEqual(base64.b64decode(self.record()['requests'][0]['body_base64']),b'{not-json}')


class FollowupTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='.t2t3-qualification-v1-test-',dir=BASE.parent)
        self.addCleanup(self.temp.cleanup);self.directory=Path(self.temp.name)
        self.inventory=json.loads((BASE/'INVENTORY.json').read_text())
        self.requests,self.payload=q.license_request(self.inventory)
        self.batch={'state':'terminal-incomplete','allowed_ids':['GHSA-%02d'%n for n in range(17)]}
        raw=json.dumps(self.batch).encode();(self.directory/'ADVISORIES.json').write_bytes(raw)
        self.original=raw;self.calls=[]
        self.cargo=b'[package]\nname="synthetic"\n'
        result=self.directory/'feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md';result.parent.mkdir(parents=True)
        result.write_text('```json\n'+json.dumps({'scan':[{}, {}, {'manifest':[{'path':'temporalio/bridge/Cargo.toml','bytes':len(self.cargo),'sha256':q.sha(self.cargo)}]}]})+'\n```\n')
        for name,value in [('ROOT',self.directory),('ADVISORIES_SHA',q.sha(raw))]:
            patcher=mock.patch.object(q,name,value);patcher.start();self.addCleanup(patcher.stop)
        patcher=mock.patch.object(q,'inventory_request',return_value=(self.inventory,b'locked'))
        patcher.start();self.addCleanup(patcher.stop)
        patcher=mock.patch.object(q,'open_followup',side_effect=self.transport)
        patcher.start();self.addCleanup(patcher.stop)

    def record(self):return json.loads((self.directory/'FOLLOWUP.json').read_text())
    def transport(self,url,payload,seconds):
        self.assertEqual(self.record()['requests'][-1]['state'],'attempted');self.calls.append(url)
        if url.startswith(q.OSV_DETAIL):raw=json.dumps({'id':url[len(q.OSV_DETAIL):],'affected':[]}).encode()
        elif url==q.FOLLOWUP_SOURCES[0]:raw=self.cargo
        elif url==q.FOLLOWUP_SOURCES[1]:raw=b'[project]\nname="synthetic"\n'
        else:
            self.assertEqual(url,q.LICENSE_BATCH);self.assertEqual(payload,self.payload)
            # Reversed response order must still associate by exact request.
            raw=json.dumps({'responses':[{'request':x,'version':{'versionKey':x['versionKey'],'licenseDetails':[{'license':'MIT','spdx':'MIT'}]}} for x in reversed(self.requests)]}).encode()
        return Response(url,raw)

    def test_complete_followup_preserves_batch_and_counts(self):
        result=q.followup(self.directory)
        self.assertEqual(result['state'],'received-review-pending');self.assertEqual(len(self.calls),20)
        self.assertEqual(result['qualification'],'not-qualified');self.assertEqual(len(self.requests),604)
        self.assertEqual((self.directory/'ADVISORIES.json').read_bytes(),self.original)
        with self.assertRaisesRegex(q.Stop,'followup-already-attempted'):q.followup(self.directory)
        self.assertEqual(len(self.calls),20)

    def test_batch_drift_prevents_any_request_or_claim(self):
        (self.directory/'ADVISORIES.json').write_bytes(b'drift')
        with self.assertRaisesRegex(q.Stop,'batch-receipt-drift'):q.followup(self.directory)
        self.assertFalse(self.calls);self.assertFalse((self.directory/'FOLLOWUP.json').exists())

    def test_detail_failure_stops_before_source_or_license_calls(self):
        q.open_followup.side_effect=lambda url,payload,seconds:Response(url,b'partial',partial=True)
        with self.assertRaises(OSError):q.followup(self.directory)
        self.assertEqual(self.record()['state'],'terminal-failed');self.assertEqual(len(self.record()['requests']),1)

    def test_source_cargo_drift_stops_before_license_post(self):
        self.cargo+=b'drift'
        with self.assertRaisesRegex(q.Stop,'sdk-cargo-source-drift'):q.followup(self.directory)
        self.assertEqual(len(self.calls),18);self.assertNotIn(q.LICENSE_BATCH,self.calls)

    def test_wrong_license_identity_duplicate_and_missing_preserve_uncertainty(self):
        request=self.requests[0];item={'request':request,'version':{'versionKey':request['versionKey'],'licenseDetails':[{'spdx':'MIT'}]}}
        with self.assertRaisesRegex(q.Stop,'license-request-association'):q.validate_licenses({'responses':[item,item]},[request])
        self.assertTrue(q.validate_licenses({'responses':[]},[request]))
        item['version']['versionKey']={'system':'GO','name':'wrong','version':'wrong'}
        self.assertTrue(any('identity-drift' in x for x in q.validate_licenses({'responses':[item]},[request])))
        item['version']['licenseDetails']=[{'spdx':'non-standard'}]
        self.assertTrue(any('nonstandard' in x for x in q.validate_licenses({'responses':[item]},[request])))
        self.assertIn('license-pagination',q.validate_licenses({'responses':[],'nextPageToken':'page2'},[request]))

    def test_phase_order_and_source_total_cap_before_socket(self):
        ledger=q.FollowupLedger(self.directory,self.batch,self.payload)
        with self.assertRaisesRegex(q.Stop,'details-not-complete'):q.receive_advisory(ledger,'source',q.FOLLOWUP_SOURCES[0],opener=q.open_followup)
        ledger.data['requests']=[{'kind':'detail','url':q.OSV_DETAIL+x,'bytes':2,'identity_verified':True} for x in self.batch['allowed_ids']]
        ledger.data['requests'] += [{'kind':'source','url':url,'bytes':1<<20,'text_verified':True} for url in q.FOLLOWUP_SOURCES]
        with self.assertRaisesRegex(q.Stop,'source-budget'):q.receive_advisory(ledger,'license',q.LICENSE_BATCH,self.payload,opener=q.open_followup)
        self.assertFalse(self.calls)


class LicensePageTests(unittest.TestCase):
    def setUp(self):
        FollowupTests.setUp(self)
        self.entries=[{'request':x,'version':{'versionKey':x['versionKey'],'licenseDetails':[{'spdx':'MIT'}]}} for x in self.requests]
        response=json.dumps({'responses':self.entries[:100],'nextPageToken':'offset-100'}).encode()
        seed={'state':'received-with-gaps','license_request_sha256':q.sha(self.payload),
              'requests':[{'body_base64':base64.b64encode(response).decode(),'sha256':q.sha(response)}]}
        raw=json.dumps(seed).encode();(self.directory/'FOLLOWUP.json').write_bytes(raw)
        self.seed_raw=raw
        patcher=mock.patch.object(q,'FOLLOWUP_SHA',q.sha(raw));patcher.start();self.addCleanup(patcher.stop)
        self.mode='normal'

    def record(self):return json.loads((self.directory/'LICENSE_PAGES.json').read_text())
    def transport(self,url,payload,seconds):
        self.assertEqual(url,q.LICENSE_BATCH);p=json.loads(payload);self.assertEqual(p['requests'],self.requests)
        entry=self.record()['requests'][-1];self.assertEqual(entry['state'],'attempted')
        self.assertEqual(entry['page_token'],p['pageToken']);self.assertEqual(entry['request_sha256'],q.sha(payload))
        self.calls.append(url);start=int(p['pageToken'].split('-')[1]);stop=min(start+(1 if self.mode=='cap' else 100),604)
        response={'responses':self.entries[start:stop]}
        if stop<604:response['nextPageToken']='offset-'+str(stop)
        if self.mode=='repeat':response['nextPageToken']=p['pageToken']
        if self.mode=='duplicate':response['responses']=[self.entries[0]]
        return Response(url,json.dumps(response).encode())

    def test_six_pages_complete_all_604_without_mutating_seed(self):
        result=q.license_pages(self.directory);self.assertTrue(result['pagination_complete'])
        self.assertEqual(result['received_version_count'],604);self.assertEqual(len(self.calls),6)
        self.assertEqual(result['unresolved'],[]);self.assertEqual((self.directory/'FOLLOWUP.json').read_bytes(),self.seed_raw)
        with self.assertRaisesRegex(q.Stop,'license-pages-already-attempted'):q.license_pages(self.directory)
        self.assertEqual(len(self.calls),6)

    def test_repeated_token_stops_before_second_socket(self):
        self.mode='repeat'
        with self.assertRaisesRegex(q.Stop,'repeated-page-token'):q.license_pages(self.directory)
        self.assertEqual(len(self.calls),1);self.assertEqual(self.record()['state'],'terminal-failed')

    def test_duplicate_across_pages_is_not_counted_as_coverage(self):
        self.mode='duplicate'
        with self.assertRaisesRegex(q.Stop,'duplicate-license-across-pages'):q.license_pages(self.directory)
        self.assertEqual(len(self.calls),1)

    def test_page_cap_retains_missing_records_and_next_token(self):
        self.mode='cap';result=q.license_pages(self.directory)
        self.assertFalse(result['pagination_complete']);self.assertEqual(len(self.calls),6)
        self.assertEqual(result['received_version_count'],106);self.assertIn('license-pagination',result['unresolved'])

    def test_seed_drift_and_malformed_cursor_stop_without_requests(self):
        (self.directory/'FOLLOWUP.json').write_bytes(b'drift')
        with self.assertRaisesRegex(q.Stop,'followup-receipt-drift'):q.license_pages(self.directory)
        self.assertFalse(self.calls)
        for token in (False,123,{},'x'*4097,'bad\n'):
            with self.assertRaisesRegex(q.Stop,'license-token-shape'):q.validate_licenses({'responses':[],'nextPageToken':token},self.requests)


if __name__ == '__main__':
    unittest.main()
