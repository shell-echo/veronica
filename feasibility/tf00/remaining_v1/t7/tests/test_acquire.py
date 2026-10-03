import hashlib
import io
from pathlib import Path
import struct
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import acquire


def archive(extra=None,invalid_binary=False):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode='w:gz') as tar:
        for name,data in [('otelcol-otlp',b'bad' if invalid_binary else struct.pack('<II',0xfeedfacf,0x100000c)),('LICENSE',b'Apache-2.0')]:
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


if __name__=='__main__':unittest.main()
