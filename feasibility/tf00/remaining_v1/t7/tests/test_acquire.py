import hashlib
import io
from pathlib import Path
import struct
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch, Mock
import json
import shutil
import signal

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import acquire


def archive(extra=None,invalid_binary=False,binary_only=False):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode='w:gz') as tar:
        for name,data in [('otelcol-otlp',b'bad' if invalid_binary else struct.pack('<II',0xfeedfacf,0x100000c)),('LICENSE',b'Apache-2.0')]:
            if binary_only and name=='LICENSE':continue
            member=tarfile.TarInfo(name);member.size=len(data);tar.addfile(member,io.BytesIO(data))
        if extra is not None:tar.addfile(extra,io.BytesIO(b''))
    return out.getvalue()


class AcquireTests(unittest.TestCase):
    def inspect(self,data):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=acquire.BASE) as tmp:
            with patch.object(acquire,'SIZE',len(data)),patch.object(acquire,'SHA',hashlib.sha256(data).hexdigest()):
                return acquire.inspect_archive(data,Path(tmp))

    def test_manual_plain_file_arm64_extraction(self):
        self.assertEqual([x['name'] for x in self.inspect(archive())],['otelcol-otlp','LICENSE'])

    def test_binary_only_archive_retains_separate_locked_publisher_license(self):
        data=archive(binary_only=True)
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=acquire.BASE) as tmp:
            root=Path(tmp);record={}
            with patch.object(acquire,'SIZE',len(data)),patch.object(acquire,'SHA',hashlib.sha256(data).hexdigest()):
                acquire.static_stage(data,root,record)
            self.assertEqual([x['name'] for x in record['members']],['otelcol-otlp'])
            self.assertEqual((root/'LICENSE').read_bytes(),(acquire.PARENT/'metadata/otel-license.txt').read_bytes())
            self.assertEqual((root/'LICENSE').stat().st_mode&0o777,0o400)
            self.assertTrue(record['qualified'])

    def test_corrected_attempt_requires_cleaned_predecessor_and_fresh_path(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=acquire.BASE) as tmp:
            root=Path(tmp)
            with patch.object(acquire,'HERE',root),patch.object(acquire,'preflight'),patch.object(acquire,'candidate_digest',return_value='locked'),patch.object(acquire.shutil,'disk_usage',return_value=Mock(free=2<<30)):
                with self.assertRaises(FileNotFoundError):acquire.execute('locked','binary-only')
                (root/'ACQUIRE_RESULT.json').write_text(json.dumps({'qualified':False,'cleanup':False,'errors':[]}))
                with self.assertRaises(ValueError):acquire.execute('locked','binary-only')
                (root/'ACQUIRE_RESULT.json').write_text(json.dumps({'qualified':False,'cleanup':True,'errors':['ValueError: required distribution members missing']}))
                (root/'attempts').mkdir();(root/'attempts/binary-only').mkdir()
                with self.assertRaises(FileExistsError):acquire.execute('locked','binary-only')
                self.assertFalse((root/'attempts/binary-only/ACQUIRE_START.json').exists())

    def test_wrong_hash_and_count_rejected(self):
        with self.assertRaisesRegex(ValueError,'integrity'):acquire.inspect_archive(b'wrong',Path('.'))

    def test_links_traversal_unexpected_duplicates_rejected(self):
        for name in ('../escape','/absolute','unexpected','LICENSE'):
            with self.assertRaises(ValueError):self.inspect(archive(tarfile.TarInfo(name)))
        for kind in (tarfile.SYMTYPE,tarfile.LNKTYPE,tarfile.DIRTYPE,tarfile.CHRTYPE):
            member=tarfile.TarInfo('README.md');member.type=kind;member.linkname='outside'
            with self.assertRaises(ValueError):self.inspect(archive(member))

    def test_wrong_machine_rejected(self):
        with self.assertRaisesRegex(ValueError,'Mach-O'):self.inspect(archive(invalid_binary=True))

    def test_redirect_origin_no_downgrade_auth_or_port(self):
        acquire.allowed(acquire.URL)
        acquire.allowed('https://release-assets.githubusercontent.com/example')
        for url in ('http://github.com/a','https://evil.test/a','https://user@github.com/a','https://github.com:444/a'):
            with self.assertRaises(ValueError):acquire.allowed(url)

    def execution(self,mode='success'):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=acquire.BASE) as tmp:
            here=Path(tmp);data=archive();stream=io.BytesIO(data);opener=Mock()
            response=Mock();response.url=acquire.URL;response.read.side_effect=stream.read
            response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
            opener.open.return_value=response
            if mode=='download':opener.open.side_effect=TimeoutError('injected download')
            before={s:signal.getsignal(s) for s in (signal.SIGINT,signal.SIGTERM,signal.SIGALRM)}
            real_stage=acquire.static_stage
            def stage(data,root,record):
                real_stage(data,root,record)
                if mode=='late-signal':
                    self.assertTrue(record['qualified'])
                    raise RuntimeError('interrupted-after-qualified')
            real_inspect=acquire.inspect_archive
            def inspection(data,root):
                result=real_inspect(data,root)
                if mode=='signal':raise RuntimeError('interrupted-15')
                return result
            real_publish=acquire.terminal.exclusive_json
            def publication(path,value):
                if mode=='publish' and path.name=='ACQUIRE_RESULT.json':raise OSError('storage injected')
                return real_publish(path,value)
            with patch.object(acquire,'HERE',here),patch.object(acquire,'preflight'),patch.object(acquire,'candidate_digest',return_value='locked'),patch.object(acquire,'SIZE',len(data)),patch.object(acquire,'SHA',hashlib.sha256(data).hexdigest()),patch.object(acquire.shutil,'disk_usage',return_value=Mock(free=2<<30)),patch.object(acquire.urllib.request,'build_opener',return_value=opener) as factory,patch.object(acquire,'inspect_archive',side_effect=inspection),patch.object(acquire,'static_stage',side_effect=stage),patch.object(acquire.terminal,'exclusive_json',side_effect=publication):
                if mode=='publish':
                    roots_before=set(acquire.BASE.glob('.tf00-remaining-otel-*'))
                    with self.assertRaises(OSError):acquire.execute('locked')
                    # No child exists. Simulate documented manual residue recovery of own fake bytes.
                    for path in set(acquire.BASE.glob('.tf00-remaining-otel-*'))-roots_before:shutil.rmtree(path)
                    result=None
                else:
                    rc=acquire.execute('locked');result=json.loads((here/'ACQUIRE_RESULT.json').read_text())
                    self.assertEqual(rc,0 if mode=='success' else 2)
                    self.assertEqual(result['qualified'],mode=='success')
                    root=Path(result['owned_root'])
                    if mode=='success':
                        self.assertEqual((root/'otelcol-otlp').stat().st_mode&0o777,0o400)
                        self.assertTrue(result['retained_inert_for_review']);shutil.rmtree(root)
                    else:self.assertFalse(root.exists());self.assertFalse(result['retained_inert_for_review'])
                    with self.assertRaises(FileExistsError):acquire.execute('locked')
                proxy=factory.call_args[0][0];self.assertEqual(proxy.proxies,{})
            for signum,handler in before.items():self.assertEqual(signal.getsignal(signum),handler)
            return result

    def test_success_retains_inert_bytes_and_one_shot(self):self.execution()
    def test_download_failure_cleans_and_never_qualifies(self):self.execution('download')
    def test_signal_after_inspection_cleans_and_never_qualifies(self):self.execution('signal')
    def test_publication_failure_restores_handlers(self):self.execution('publish')
    def test_signal_after_qualified_flag_never_returns_success(self):self.execution('late-signal')

    def test_terminal_alarm_in_cleanup_propagates_without_publication(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=acquire.BASE) as tmp:
            here=Path(tmp);old=set(acquire.BASE.glob('.tf00-remaining-otel-*'))
            before={s:signal.getsignal(s) for s in (signal.SIGINT,signal.SIGTERM,signal.SIGALRM)}
            real_remove=shutil.rmtree
            try:
                with patch.object(acquire,'HERE',here),patch.object(acquire,'preflight'),patch.object(acquire,'candidate_digest',return_value='locked'),patch.object(acquire.shutil,'disk_usage',return_value=Mock(free=2<<30)),patch.object(acquire,'download',side_effect=OSError('download fail')),patch.object(acquire.shutil,'rmtree',side_effect=lambda root:acquire.terminal_timeout(signal.SIGALRM,None)):
                    with self.assertRaises(acquire.TerminalTimeout):acquire.execute('locked')
                self.assertTrue((here/'ACQUIRE_START.json').exists())
                self.assertFalse((here/'ACQUIRE_RESULT.json').exists())
                for signum,handler in before.items():self.assertEqual(signal.getsignal(signum),handler)
            finally:
                for root in set(acquire.BASE.glob('.tf00-remaining-otel-*'))-old:real_remove(root)

    def test_eof_after_aggregate_deadline_rejected(self):
        response=Mock();response.url=acquire.URL;response.read.return_value=b''
        response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
        opener=Mock();opener.open.return_value=response
        with patch.object(acquire.urllib.request,'build_opener',return_value=opener),patch.object(acquire.time,'monotonic',side_effect=[0,1,91]):
            with self.assertRaisesRegex(TimeoutError,'after read'):acquire.download()

    def test_capacity_and_digest_gates_precede_start(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=acquire.BASE) as tmp:
            root=Path(tmp)
            with patch.object(acquire,'HERE',root),patch.object(acquire,'preflight'),patch.object(acquire,'candidate_digest',return_value='locked'),patch.object(acquire.shutil,'disk_usage',return_value=Mock(free=1)):
                with self.assertRaises(ValueError):acquire.execute('wrong')
                with self.assertRaisesRegex(RuntimeError,'GiB'):acquire.execute('locked')
                self.assertEqual(list(root.iterdir()),[])


if __name__=='__main__':unittest.main()
