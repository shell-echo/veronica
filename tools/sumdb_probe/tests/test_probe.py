"""Fixed upstream vectors and fail-closed boundaries; no signing or networking."""
import base64
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location('fixed_probe', Path(__file__).parents[1] / 'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
OLD = p.CHECKS / 'ct247-20261104/intake'
NEW = p.CHECKS / 'ct248-20261104/intake'
ZIP_H1 = 'h1:Oy607GVXHs7RtbggtPBnr2RmDArIsAefDwvrdWvRhGs='
MOD_H1 = 'h1:/XxbfmMg8lxefKM7IXC3fBNl/7bRcc72aCRzEWrmP2Q='
PUBLIC = bytes.fromhex('d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a')
SIGNATURE = bytes.fromhex('e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555f'
                          'b8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b')


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zip = p.read_input(OLD / 'snappy-v1.0.0.zip', 8388608)
        cls.mod = p.read_input(OLD / 'snappy-v1.0.0.mod', 4096)
        cls.lookup = p.read_input(OLD / 'sumdb-lookup.txt', 65536)
        cls.latest = p.read_input(NEW / 'sumdb-latest.txt', 65536)
        cls.note = p.parse_lookup(cls.lookup)[2]

    def test_upstream_hash1_transcript(self):
        # x/mod hash_test.go TestHash1: sorted abc/xyz with "data for " content.
        expected = (hashlib.sha256(b'data for abc').hexdigest() + '  abc\n' +
                    hashlib.sha256(b'data for xyz').hexdigest() + '  xyz\n').encode()
        h, text = p._summary([('xyz', b'data for xyz'), ('abc', b'data for abc')])
        self.assertEqual(text, expected)
        self.assertEqual(h, 'h1:' + base64.b64encode(hashlib.sha256(expected).digest()).decode())

    def test_upstream_hashzip_names(self):
        expected = (hashlib.sha256(b'data for abc').hexdigest() + '  prefix/abc\n' +
                    hashlib.sha256(b'data for xyz').hexdigest() + '  prefix/xyz\n').encode()
        h, text = p._summary([('prefix/xyz', b'data for xyz'), ('prefix/abc', b'data for abc')])
        self.assertEqual(text, expected)
        self.assertEqual(h, 'h1:' + base64.b64encode(hashlib.sha256(expected).digest()).decode())

    def test_empty_sha_vector(self):
        self.assertEqual(p._summary([]), ('h1:47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=', b''))

    def test_ambiguous_names_rejected(self):
        for entries in [[('a\nb', b'')], [('a\rb', b'')], [('a', b''), ('a', b'')]]:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                p._summary(entries)

    def test_names_content_order_and_two_spaces(self):
        h, text = p._summary([('a', b'1'), ('b', b'2')])
        self.assertNotEqual(h, p._summary([('c', b'1'), ('b', b'2')])[0])
        self.assertNotEqual(h, p._summary([('a', b'0'), ('b', b'2')])[0])
        for bad in [b''.join(text.splitlines(keepends=True)[::-1]), text.replace(b'  ', b' ')]:
            self.assertNotEqual(h, 'h1:' + base64.b64encode(hashlib.sha256(bad).digest()).decode())

    def test_actual_two_h1_and_mod_name(self):
        self.assertEqual(p._zip_summary(self.zip)[0], ZIP_H1)
        self.assertEqual(p._summary([('go.mod', self.mod)])[0], MOD_H1)
        self.assertNotEqual(p._summary([('other', self.mod)])[0], MOD_H1)
        self.assertNotEqual(p.sha(self.zip), ZIP_H1[3:])

    def test_zip_encoding_not_h1_and_top_raw_drift(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(self.zip)) as source, zipfile.ZipFile(buffer, 'w') as dest:
            for name in reversed(source.namelist()):
                info = zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0))
                dest.writestr(info, source.read(name), compress_type=zipfile.ZIP_STORED)
        other = buffer.getvalue()
        self.assertNotEqual(other, self.zip)
        self.assertEqual(p._zip_summary(other), p._zip_summary(self.zip))
        with self.assertRaisesRegex(ValueError, 'ZIP drift'):
            p.observe(other, self.mod, self.lookup, self.latest)

    def test_fixed_raw_input_drift(self):
        for z, m in [(self.zip[:-1], self.mod), (self.zip, self.mod + b'\n')]:
            with self.assertRaises(ValueError):
                p.observe(z, m, self.lookup, self.latest)

    def test_rfc8032_public_verify(self):
        p._verify_raw(PUBLIC, SIGNATURE, b'')
        for public, sig, msg in [(PUBLIC, SIGNATURE, b'x'), (PUBLIC, bytes(64), b''),
                                 (bytes(32), SIGNATURE, b''), (PUBLIC[:-1], SIGNATURE, b''),
                                 (PUBLIC, SIGNATURE[:-1], b'')]:
            with self.subTest(lengths=(len(public), len(sig))), self.assertRaises(ValueError):
                p._verify_raw(public, sig, msg)

    def test_actual_checkpoint_signature_only(self):
        result = p.verify_checkpoint(self.note)
        self.assertTrue(result['checkpoint_signature_verified'])
        self.assertEqual(result['tree_size'], 70777543)
        self.assertEqual(result['root_hash'], 'jMjGyAq6LyXWVT5RA66IlqIfJp3GKVuWm4B+NIEshB0=')
        for key in ['inclusion_verified', 'consistency_verified', 'current_or_publisher_authorized']:
            self.assertIs(result[key], False)

    def test_checkpoint_tampered_text_and_signature(self):
        for note in [self.note.replace(b'70777543', b'70777544'),
                     self.note.replace(b'Az3grrds', b'Az3grrdt')]:
            with self.subTest(note=note[:40]), self.assertRaises(ValueError):
                p.verify_checkpoint(note)

    def test_checkpoint_envelope_rejections(self):
        for note in [self.note + b'x', self.note[:-1], self.note + self.note,
                     self.note.replace(b'sum.golang.org ', b'evil.example '),
                     self.note.replace(b'70777543', b'070777543'),
                     self.note.replace(b'70777543', b'1000000000000'),
                     self.note.replace(b'Az3gr', b'Bz3gr'), self.note + b'\n',
                     self.note.replace(b'\n', b'\r\n'), b'x' * 65537]:
            with self.subTest(note=note[:40]), self.assertRaises(ValueError):
                p.parse_checkpoint(note)

    def test_canonical_base64(self):
        for raw in [b'!!!!', b'AA== ', b'AB==', b'AA', b'AA===']:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                p._b64(raw, 1)

    def test_selected_root_not_from_response(self):
        with patch.object(p, 'KEY', p.KEY.replace('033de0ae', '00000000')):
            with self.assertRaisesRegex(ValueError, 'key identity'):
                p.parse_checkpoint(self.note)

    def test_record_replacement_keeps_signature_not_authentication(self):
        replacement = self.lookup.replace(b'35106684', b'35106685')
        self.assertEqual(p.parse_lookup(replacement)[2], self.note)
        result, _, _ = p.observe(self.zip, self.mod, replacement, self.latest)
        self.assertEqual(result['lookup_record_number'], 35106685)
        self.assertTrue(result['lookup_checkpoint']['checkpoint_signature_verified'])
        for name in ['record_authenticated', 'log_inclusion_verified', 'log_consistency_verified',
                     'publisher_authorized', 'current_verified', 'Go_or_Snappy_execution_admitted']:
            self.assertIs(result[name], False)

    def test_fixed_notes_rechecked_after_read(self):
        p.fixed_note_inputs(self.lookup, self.latest)
        changed = self.lookup.replace(b'35106684', b'35106685')
        self.assertEqual(p.parse_lookup(changed)[2], self.note)
        with self.assertRaisesRegex(ValueError, 'lookup drift'):
            p.fixed_note_inputs(changed, self.latest)
        with self.assertRaisesRegex(ValueError, 'latest drift'):
            p.fixed_note_inputs(self.lookup, self.note)
        result, _, _ = p.observe(self.zip, self.mod, self.lookup, self.latest)
        self.assertEqual(result['lookup_raw_sha256'], p.LOOKUP_SHA)
        self.assertEqual(result['latest_raw_sha256'], p.LATEST_SHA)
        # Simulate mutation after the parent's hash check: CLI must reject before API/output.
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as folder:
            changed_path = Path(folder) / 'lookup'
            changed_path.write_bytes(changed)
            work = Path(folder) / 'output'
            args = ['probe.py', '--zip', str(OLD / 'snappy-v1.0.0.zip'),
                    '--mod', str(OLD / 'snappy-v1.0.0.mod'), '--lookup', str(changed_path),
                    '--latest', str(NEW / 'sumdb-latest.txt'), '--work-dir', str(work)]
            with patch.object(sys, 'argv', args), patch.object(p, '_load_verifier', side_effect=AssertionError('must not import')):
                with self.assertRaisesRegex(ValueError, 'lookup drift'):
                    p.main()
            self.assertFalse(work.exists())

    def test_lookup_wrong_module_hash_and_order(self):
        bad_hash = self.lookup.replace(b'Oy607', b'Py607')
        with self.assertRaisesRegex(ValueError, 'untrusted record'):
            p.observe(self.zip, self.mod, bad_hash, self.latest)
        for data in [self.lookup.replace(b'v1.0.0 ', b'v1.0.1 '), self.lookup + self.lookup,
                     self.lookup.replace(b'35106684', b'035106684')]:
            with self.assertRaises(ValueError):
                p.parse_lookup(data)
        with self.assertRaisesRegex(ValueError, 'ordering'):
            p.observe(self.zip, self.mod, self.lookup.replace(b'35106684', b'70777543'), self.latest)

    def test_runtime_guard_and_source_drift(self):
        result = p.inspect_runtime()
        self.assertEqual(result['regular_files_equal_archive'], 1643)
        self.assertEqual(result['links_equal_archive'], 9)
        self.assertEqual(len(result['archive_pyc_not_trusted']), 3)
        original = Path.read_bytes
        def changed(path):
            raw = original(path)
            return b'x' * len(raw) if str(path).endswith('runtime/python/lib/python3.13/encodings/__init__.py') else raw
        with patch.object(Path, 'read_bytes', changed), self.assertRaisesRegex(ValueError, 'runtime installed content drift'):
            p.inspect_runtime()

    def test_old_runtime_caches_must_be_bypassed(self):
        p.check_environment()
        with patch.object(sys, 'pycache_prefix', None), self.assertRaises(ValueError):
            p.check_environment()
        with patch.object(sys, 'pycache_prefix', '/tmp/untrusted'), self.assertRaises(ValueError):
            p.check_environment()

    def test_backend_static_closure(self):
        result = p.inspect_backend()
        self.assertEqual(result['versions']['cryptography'], '50.0.2')
        self.assertEqual(result['installed_files'], 281)
        self.assertEqual(result['external_packages_imported_by_inspection'], 0)
        self.assertIs(result['restored'], False)

    def test_backend_lock_and_installed_drift(self):
        original = Path.read_bytes
        for fragment in ['requirements.lock', 'cryptography/__init__.py']:
            def changed(path, fragment=fragment):
                value = original(path)
                return b'x' * len(value) if str(path).endswith(fragment) else value
            with patch.object(Path, 'read_bytes', changed), self.assertRaises(ValueError):
                p.inspect_backend()

    def test_environment_unknown_rejected(self):
        p.check_environment()
        with patch.dict(os.environ, {'PYTHONPATH': '/tmp/unreviewed'}), self.assertRaises(ValueError):
            p.check_environment()

    def test_path_size_link_and_traversal_rejected(self):
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as name:
            folder = Path(name)
            leaf = folder / 'data'
            leaf.write_bytes(b'1234')
            self.assertEqual(p.read_input(leaf, 4), b'1234')
            with self.assertRaises(ValueError):
                p.read_input(leaf, 3)
            link = folder / 'link'
            link.symlink_to(leaf)
            for path in [link, folder / '..' / folder.name / 'data', Path('/tmp/other')]:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    p.read_input(path, 4)

    def test_old_work_directory_rejected(self):
        args = ['probe.py', '--zip', str(OLD / 'snappy-v1.0.0.zip'), '--mod', str(OLD / 'snappy-v1.0.0.mod'),
                '--lookup', str(OLD / 'sumdb-lookup.txt'), '--latest', str(NEW / 'sumdb-latest.txt'),
                '--work-dir', os.environ['TMPDIR']]
        with patch.object(sys, 'argv', args), self.assertRaisesRegex(ValueError, 'new owned'):
            p.main()


if __name__ == '__main__':
    unittest.main()
