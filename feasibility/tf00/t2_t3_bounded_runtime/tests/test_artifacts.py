import importlib.util
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tf00_artifacts', HERE / 'artifacts.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


class MaterializationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='.t2t3-bounded-archive-', dir=HERE.parent)
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def archive(self, names):
        p = self.root / 'fixture.whl'
        with zipfile.ZipFile(p, 'w') as z:
            for name, content in names:
                z.writestr(name, content)
        return p

    def manifest(self, name='a', content=b'abc'):
        import hashlib
        return [dict(kind='regular', path=name, bytes=len(content), sha256=hashlib.sha256(content).hexdigest())]

    def test_digest_and_actual_tree_are_checked(self):
        archive = self.archive([('a', b'abc')])
        dest = self.root / 'selected'
        a.materialize(archive, dest, self.manifest())
        self.assertEqual(a.verify_tree(dest, self.manifest()), 1)
        (dest/'a').chmod(0o600)
        (dest/'a').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'member drift'):
            a.verify_tree(dest, self.manifest())

    def test_unrequested_native_member_rejected(self):
        archive = self.archive([('a', b'abc'), ('evil.so', b'x')])
        with self.assertRaisesRegex(ValueError, 'unexpected member'):
            a.materialize(archive, self.root/'out', self.manifest())

    def test_digest_mismatch_rejected(self):
        archive = self.archive([('a', b'bad')])
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            a.materialize(archive, self.root/'out', self.manifest())

    def test_paths_rejected(self):
        for name in ('../a', '/a', 'a/../../b', 'a//b', './a', 'a\\b'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                a.safe_path(name)

    def test_missing_member_rejected(self):
        archive = self.archive([])
        with self.assertRaisesRegex(ValueError, 'missing'):
            a.materialize(archive, self.root/'out', self.manifest())

    def test_duplicate_member_rejected(self):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            archive = self.archive([('a', b'abc'), ('a', b'abc')])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            a.materialize(archive, self.root/'out', self.manifest())

    def test_link_escape_even_if_manifest_contains_it(self):
        archive = self.root/'a.tar.gz'
        with tarfile.open(archive, 'w:gz') as t:
            e = tarfile.TarInfo('link'); e.type=tarfile.SYMTYPE; e.linkname='../escape'; t.addfile(e)
        with self.assertRaisesRegex(ValueError, 'link escape'):
            a.materialize(archive, self.root/'out', [dict(kind='symlink',path='link',target='../escape')])

    def test_exact_lock_has_seven_fixed_inspected_artifacts(self):
        import json
        items = json.loads((HERE/'ARTIFACTS.json').read_text())
        evidence = a.evidence()
        transfers = {x['name']:x for x in evidence['transfers']}
        self.assertEqual(len(items), 7)
        self.assertEqual(sum(x['size'] for x in items), a.MAX_TOTAL)
        for item in items:
            self.assertEqual(item['sha256'], transfers[item['name']]['sha256'])
            self.assertEqual(item['size'], transfers[item['name']]['bytes'])


if __name__ == '__main__':
    unittest.main()
