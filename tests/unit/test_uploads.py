from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from veronica.adapters.document_conversion_boundary import convert
from veronica.adapters.upload_worker import install


def package(parts):
    buf = BytesIO()
    with ZipFile(buf, 'w') as archive:
        for name, content in parts.items():
            archive.writestr(name, content)
    return buf.getvalue()


class UploadConversionTest(unittest.TestCase):
    def test_positioned_text(self):
        for ext, parts, marker, status in (
            ('.docx', {'word/document.xml': '<doc><p><t>你好</t></p></doc>'}, 'Document', 'partial'),
            ('.pptx', {'ppt/presentation.xml': '<p xmlns:r="rel"><sldIdLst><sldId r:id="b"/><sldId r:id="a"/></sldIdLst></p>',
                       'ppt/_rels/presentation.xml.rels': '<rels><rel Id="a" Target="slides/slide1.xml"/><rel Id="b" Target="slides/slide7.xml"/></rels>',
                       'ppt/slides/slide1.xml': '<slide><p><t>last</t></p></slide>',
                       'ppt/slides/slide2.xml': '<slide><p><t>unused</t></p></slide>',
                       'ppt/slides/slide7.xml': '<slide><p><t>你好</t></p></slide>'}, 'Slide 1 (ppt/slides/slide7.xml)', 'success'),
            ('.xlsx', {'xl/workbook.xml': '<w xmlns:r="rel"><sheets><sheet r:id="x" name="数据"/></sheets></w>',
                       'xl/_rels/workbook.xml.rels': '<rels><rel Id="x" Target="worksheets/sheet3.xml"/></rels>',
                       'xl/worksheets/sheet3.xml': '<sheet><c r="A1" t="s"><v>0</v></c></sheet>',
                       'xl/sharedStrings.xml': '<sst><si><t>你好</t></si></sst>'}, 'Worksheet 1 数据', 'success'),
        ):
            actual, text = convert(package(parts), ext)
            self.assertEqual(actual, status)
            self.assertIn(marker, text.decode())
            self.assertIn('你好', text.decode())
            self.assertIn('Untrusted', text.decode())
            self.assertNotIn('unused', text.decode())
            if ext == '.pptx':
                self.assertLess(text.decode().index('你好'), text.decode().index('last'))

    def test_macro_and_external_data_are_never_interpreted(self):
        for path in ('word/vbaProject.bin', 'xl/externalLinks/data.xml'):
            self.assertEqual(convert(package({path: 'unused', 'word/document.xml': '<doc><p><t>x</t></p></doc>'}),
                                     '.docx'), ('failed', b''))
        self.assertEqual(convert(b'abc', '.txt'), ('unsupported', b''))

    def test_install_cannot_replace_original(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'uploads' / 'a.md'
            path.parent.mkdir()
            path.write_bytes(b'original')
            with self.assertRaises(FileExistsError):
                install(directory, path.name, 'tmp', 0, b'new', sha256(b'new').hexdigest())
            self.assertEqual(path.read_bytes(), b'original')

    def test_replay_after_link_before_unlink(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'uploads' / 'a.md'
            path.parent.mkdir()
            path.write_bytes(b'original')
            tmp = Path(directory) / '.upload-recovery'
            tmp.hardlink_to(path)
            install(directory, path.name, tmp.name, 0, b'original', sha256(b'original').hexdigest())
            self.assertEqual(path.stat().st_nlink, 1)
            self.assertFalse(tmp.exists())

    def test_cleanup_never_creates_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            install(directory, 'a.md', '.upload-temp', -1, b'', '')
            self.assertEqual(list(Path(directory).iterdir()), [])
