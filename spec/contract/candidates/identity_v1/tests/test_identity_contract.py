"""Independent byte vectors and boundary/adversarial tests; no live platform claims."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import struct
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate as v

REPO = ROOT.parents[3]
CHECKS = REPO / 'plans/contract_foundation/.checks'
CHECKS.mkdir(parents=True, exist_ok=True)


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas = v.Schemas()
        cls.data = v.read_json(ROOT / 'fixtures/reference.json')['context']
        cls.context = v.FixtureContext(cls.data, cls.schemas)

    def rejected(self, layer, code, function, *args):
        with self.assertRaises(v.Rejection) as error:
            function(*args)
        self.assertEqual((layer, code), (error.exception.layer, error.exception.code))

    def test_all_declared_fixtures_offline(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            result = v.run_fixtures()
        self.assertEqual(result['total'], 78)
        self.assertFalse(result['platform_gate'])

    def test_cbor_native_encoder_guard(self):
        nested = []
        nested.append(nested)
        class String(str):
            pass
        class Array(list):
            pass
        with patch.object(v.cbor2, 'dumps', side_effect=AssertionError('native encoder reached')):
            for value in [nested, ['s', 'o', nested], ['s', 'o', String('x')], Array(['s', 'o', 'x']), ['s', 'o', 3], ('s', 'o', 'x')]:
                self.rejected('shape', 'identity-tuple', v.encode_identity, value)
            self.rejected('resource', 'size', v.encode_identity, ['s', 'o', 'x' * v.LIMIT])

    def test_cbor_native_decoder_guard(self):
        bad = [b'\xc0\x83\x61s\x61o\x61x', b'\xa0', b'\x9f\xff', b'\x83\x81\x00\x60\x60',
               bytes.fromhex('836173616f780178'), bytes.fromhex('836173616f617800'), b'\x83\xf6\x60\x60']
        with patch.object(v.cbor2, 'loads', side_effect=AssertionError('native decoder reached')):
            for raw in bad:
                self.rejected('canonical', 'cbor-profile', v.decode_identity, raw)
            self.rejected('resource', 'size', v.decode_identity, bytes.fromhex('837bffffffffffffffff'))
            self.rejected('resource', 'size', v.decode_identity, b'\x00' * (v.LIMIT + 1))

    def test_cbor_length_boundaries_independent(self):
        for size, prefix in [(23, '77'), (24, '7818'), (255, '78ff'), (256, '790100')]:
            with self.subTest(size=size):
                expected = bytes.fromhex('836173616f' + prefix) + b'x' * size
                self.assertEqual(v.encode_identity(['s', 'o', 'x' * size]), expected)
                self.assertEqual(v.decode_identity(expected), ['s', 'o', 'x' * size])

    def test_nonminimal_array_length(self):
        self.rejected('canonical', 'cbor-profile', v.decode_identity, bytes.fromhex('98036173616f6178'))

    def test_unicode_scalar_rejection(self):
        self.rejected('parse', 'unicode', v.encode_identity, ['s', 'o', '\ud800'])
        self.rejected('parse', 'unicode', v.parse_json, b'"\xff"')
        self.rejected('parse', 'unicode', v.canonical_json, {'\udfff': 1})

    def test_case_space_and_partition_preserved(self):
        values = [['s', 'o', 'X'], ['s', 'o', 'x'], ['s', 'o', ' x '], ['s', 'o:a', 'b'], ['s', 'o', 'a:b']]
        self.assertEqual(len({v.encode_identity(x) for x in values}), len(values))

    def test_rfc8785_ieee_vectors(self):
        # RFC 8785 Appendix B, IEEE bits as independent input (not parsed decimals).
        for bits, expected in [('8000000000000000', b'0'), ('0000000000000001', b'5e-324'),
                               ('7fefffffffffffff', b'1.7976931348623157e+308'),
                               ('4340000000000000', b'9007199254740992'),
                               ('44b52d02c7e14af6', b'1e+23'),
                               ('3eb0c6f7a0b5ed8d', b'0.000001')]:
            self.assertEqual(v.canonical_json(struct.unpack('>d', bytes.fromhex(bits))[0]), expected)

    def test_json_no_python_extensions_or_callbacks(self):
        class Number(int):
            pass
        values = [(1, 2), {1: 'x'}, Number(1), b'x', {1, 2}, object()]
        for value in values:
            self.rejected('shape', 'json-type', v.canonical_json, value)
        for value in [float('nan'), float('inf'), -float('inf'), 2**53]:
            self.rejected('parse', 'number-domain', v.canonical_json, value)

    def test_json_cycle_and_depth(self):
        value = []
        value.append(value)
        self.rejected('resource', 'depth', v.canonical_json, value)
        self.rejected('resource', 'depth', v.parse_json, '[' * 1000 + '0' + ']' * 1000)
        self.rejected('resource', 'size', v.parse_json, b' ' * (v.LIMIT + 1))

    def test_decimal_precision_and_safe_edges(self):
        self.assertEqual(v.parse_json('9007199254740991'), 9007199254740991)
        self.assertEqual(v.parse_json('-9007199254740991'), -9007199254740991)
        for raw in ['9007199254740993', '-9007199254740992']:
            self.rejected('parse', 'number-domain', v.parse_json, raw)
        for raw in ['9007199254740993.0', '333333333.33333329', '1e-400']:
            self.rejected('parse', 'number-precision', v.parse_json, raw)

    def test_extreme_exponent_has_stable_rejection(self):
        for raw in ['1e' + '9' * 1000, '1e-' + '9' * 1000]:
            self.rejected('parse', 'number-domain', v.parse_json, raw)

    def test_digest_shape_exact_length_and_no_terminal_newline(self):
        ref = {'kind': 'FactVersionRef', 'target_type': v.TARGET,
               'identity': ['fixture.note', 'fixture.owner', 'n', '1']}
        self.schemas.check('reference', {**ref, 'content_digest': 'sha256:' + '0' * 64})
        for digest in ['sha256:' + '0' * 64 + '\n', 'sha256:' + '0' * 63, 'sha256:' + '0' * 65]:
            self.rejected('shape', 'schema', self.schemas.check, 'reference', {**ref, 'content_digest': digest})

    def test_context_detaches_namespace_inputs(self):
        data = copy.deepcopy(self.data)
        context = v.FixtureContext(data, self.schemas)
        data['spaces'][0]['owners'].append('intruder')
        data['spaces'][0]['versioned'] = False
        self.rejected('semantic', 'unknown-owner', context.admit, ['fixture.note', 'intruder', 'n', '1'])
        self.assertEqual(context.admit(['fixture.note', 'fixture.owner', 'n', '1']), 'fixture-valid')

    def test_hex_fixture_wrong_type_is_not_resource_exhaustion(self):
        self.rejected('parse', 'input-type', v.evaluate,
                      {'check': 'identity.decode', 'input': {}}, self.context, self.schemas)

    def test_zero_coercion_or_default_insertion(self):
        value = {'kind': 'PlannedTargetRef', 'identity': ['fixture.note', 'fixture.owner', 'x', '1']}
        before = copy.deepcopy(value)
        self.rejected('shape', 'schema', self.schemas.check, 'reference', value)
        self.assertEqual(value, before)

    def test_reference_binds_full_identity_not_equal_content(self):
        source = self.data['facts'][0]
        changed = copy.deepcopy(source)
        changed['identity'][2] = 'other'
        self.assertNotEqual(self.context.payload_digest(source), self.context.payload_digest(changed))
        changed['identity'][3] = '2'
        self.assertNotEqual(self.context.payload_digest(source), self.context.payload_digest(changed))

    def test_payload_closure_no_generic_resolver(self):
        for field in ['acceptance', 'result', 'content_digest', 'git_commit']:
            fact = {**self.data['facts'][0], field: 'invented'}
            self.rejected('shape', 'schema', self.context.payload_digest, fact)
        fact = {**self.data['facts'][0], 'target_type': 'KernelBaselineRevision'}
        self.rejected('shape', 'schema', self.context.payload_digest, fact)

    def test_ordinary_instance_needs_context_not_public_registration(self):
        self.assertEqual(self.context.admit(['fixture.instance', 'fixture.owner', 'local']), 'fixture-valid')
        self.rejected('semantic', 'unknown-owner', self.context.admit, ['fixture.instance', 'external-alias', 'local'])

    def test_duplicate_context_facts_spaces_and_retired(self):
        for key in ['facts', 'spaces', 'retired']:
            data = copy.deepcopy(self.data)
            data[key].append(copy.deepcopy(data[key][0]))
            self.rejected('semantic', 'context-duplicate', v.FixtureContext, data, self.schemas)

    def test_context_rejects_bad_or_borrowed_fact_type(self):
        data = copy.deepcopy(self.data)
        data['facts'][0]['identity'] = ['fixture.instance', 'fixture.owner', 'n']
        self.rejected('semantic', 'type-binding', v.FixtureContext, data, self.schemas)

    def test_payload_preserves_non_nfc_content(self):
        fact = copy.deepcopy(self.data['facts'][0])
        fact['payload']['text'] = 'e\u0301'
        a = self.context.payload_digest(fact)
        fact['payload']['text'] = 'é'
        self.assertNotEqual(a, self.context.payload_digest(fact))

    def test_planned_is_pure_and_non_granting(self):
        ref = {'kind': 'PlannedTargetRef', 'target_type': v.TARGET, 'identity': ['fixture.note', 'fixture.owner', 'new', '1']}
        before = copy.deepcopy(self.context.facts)
        self.assertEqual(self.context.reference(ref), 'fixture-planned')
        self.assertEqual(self.context.facts, before)
        self.rejected('semantic', 'unresolved-fact', self.context.reference,
                      {**ref, 'kind': 'FactVersionRef', 'content_digest': 'sha256:' + '0' * 64})

    def test_unknown_check_and_schema_ref_fail_without_network(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            self.rejected('shape', 'unknown-check', self.schemas.check, 'unknown', {})
            self.rejected('shape', 'unknown-check', v.Schemas.check_keywords, {'format': 'unregistered'})
            self.rejected('shape', 'schema-reference', v.Schemas.check_keywords, {'$ref': 'https://example.org/evil'})
            self.rejected('shape', 'schema-reference', v.Schemas.check_keywords, {'$ref': 'file:///etc/passwd'})
            self.rejected('shape', 'unknown-check', v.evaluate, {'check': 'eval', 'input': 'x'}, self.context, self.schemas)

    def test_fixture_unknown_check_rejected_by_schema(self):
        data = v.read_json(ROOT / 'fixtures/reference.json')
        data['cases'][0]['check'] = 'arbitrary-callback'
        self.rejected('shape', 'schema', self.schemas.check, 'fixture', data)

    def test_fixture_enumeration_cannot_skip_file_or_case(self):
        import shutil
        with tempfile.TemporaryDirectory(prefix='ct01-test-', dir=CHECKS) as temp:
            root = Path(temp)
            for name in ('schemas', 'fixtures'):
                shutil.copytree(ROOT / name, root / name)
            data = v.read_json(root / 'fixtures/reference.json')
            data['cases'][0]['id'] = 'encode-basic'
            (root / 'fixtures/reference.json').write_text(json.dumps(data))
            self.rejected('semantic', 'fixture-duplicate', v.run_fixtures, root)
            (root / 'fixtures/extra.json').write_text('{}')
            self.rejected('shape', 'fixture-closure', v.run_fixtures, root)


class SetupBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('ct01_setup', REPO / 'tools/contract/setup.py')
        cls.setup = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.setup)

    def test_disallowed_urls(self):
        for url in ['http://github.com/a', 'https://evil.example/a', 'https://user:password@github.com/a', 'file:///tmp/a', 'https://github.com:444/a']:
            with self.assertRaises(ValueError):
                self.setup.check_url(url)

    def test_child_environment_drops_injection_and_credentials(self):
        import os
        hostile = {'DYLD_INSERT_LIBRARIES': '/hostile.dylib', 'DYLD_LIBRARY_PATH': '/hostile',
                   'LD_PRELOAD': '/hostile.so', '__PYVENV_LAUNCHER__': '/other/python',
                   'PYTHONPATH': '/hostile', 'AWS_SECRET_ACCESS_KEY': 'fixture-only', 'HTTPS_PROXY': 'http://evil'}
        with patch.dict(os.environ, hostile):
            env = self.setup.child_environment('/owned/tmp')
        self.assertEqual(set(env), {'PATH', 'LC_ALL', 'LANG', 'TMPDIR'})
        self.assertTrue(set(env).isdisjoint(hostile))

    def test_installer_bootstrap_ignores_cwd_shadow(self):
        import subprocess
        import zipfile
        with tempfile.TemporaryDirectory(prefix='ct01-shadow-', dir=CHECKS) as temp:
            root = Path(temp)
            (root / 'installer.py').write_text("raise AssertionError('cwd shadow executed')\n")
            wheel = root / 'synthetic.whl'
            with zipfile.ZipFile(wheel, 'w') as archive:
                archive.writestr('installer/__init__.py', '')
                archive.writestr('installer/__main__.py', "print('verified synthetic wheel')\n")
            command = self.setup.installer_command(sys.executable, wheel, [])
            result = subprocess.run(command, cwd=root, env=self.setup.child_environment(root),
                                    check=True, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.stdout.strip(), 'verified synthetic wheel')

    def test_interrupted_download_cleans_owned_partial_and_restores_signals(self):
        import signal
        from unittest.mock import Mock
        previous = (signal.getsignal(signal.SIGALRM), signal.getsignal(signal.SIGTERM))
        for interruption in ['keyboard', 'sigterm']:
            with self.subTest(interruption=interruption), tempfile.TemporaryDirectory(prefix='ct01-partial-', dir=CHECKS) as temp:
                opener = Mock()
                if interruption == 'keyboard':
                    opener.open.side_effect = KeyboardInterrupt
                else:
                    opener.open.side_effect = lambda *a, **k: signal.raise_signal(signal.SIGTERM)
                item = {'filename': 'fixture.bin', 'url': 'https://files.pythonhosted.org/fixture',
                        'size': 1, 'sha256': '0' * 64}
                with patch.object(self.setup, 'ARTIFACTS', Path(temp)), \
                        patch.object(self.setup.socket, 'create_connection', side_effect=OSError), \
                        patch.object(self.setup.urllib.request, 'build_opener', return_value=opener):
                    with self.assertRaises(KeyboardInterrupt):
                        self.setup.acquire(item)
                self.assertFalse((Path(temp) / 'fixture.bin.part').exists())
                self.assertEqual(opener.open.call_count, 1)
                self.assertEqual(previous, (signal.getsignal(signal.SIGALRM), signal.getsignal(signal.SIGTERM)))

    def test_tar_escape_links_types_duplicates(self):
        for names in [[('../escape', 'file')], [('python/a', 'link-out')], [('python/a', 'fifo')],
                      [('python/a', 'file'), ('python/a', 'file')], [('python/a', 'link-in'), ('python/a/x', 'file')]]:
            with self.subTest(names=names), tempfile.TemporaryDirectory(prefix='ct01-tar-', dir=CHECKS) as temp:
                path = Path(temp) / 'bad.tar.gz'
                with tarfile.open(path, 'w:gz') as archive:
                    for name, kind in names:
                        member = tarfile.TarInfo(name)
                        if kind.startswith('link'):
                            member.type = tarfile.SYMTYPE
                            member.linkname = '../../escape' if kind == 'link-out' else 'target'
                        elif kind == 'fifo':
                            member.type = tarfile.FIFOTYPE
                        archive.addfile(member)
                with patch.object(self.setup, 'ARTIFACTS', Path(temp)), self.assertRaises(ValueError):
                    self.setup.inspect_runtime(path)
                self.assertFalse((Path(temp) / 'runtime').exists())

    def test_locked_wheel_record_corruption_rejected(self):
        import base64
        import csv
        import zipfile
        item = {'name': 'fixture', 'version': '1', 'requires_python': '>=3.10', 'requires_dist': []}
        files = {'fixture/__init__.py': b'# fixture only\n',
                 'fixture-1.dist-info/METADATA': b'Name: fixture\nVersion: 1\nRequires-Python: >=3.10\n',
                 'fixture-1.dist-info/LICENSE': b'Fixture text, no package code.\n'}
        record = io.StringIO()
        writer = csv.writer(record)
        for name, data in files.items():
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode()
            writer.writerow([name, 'sha256=' + digest, str(len(data))])
        writer.writerow(['fixture-1.dist-info/RECORD', '', ''])
        files['fixture-1.dist-info/RECORD'] = record.getvalue().encode()
        with tempfile.TemporaryDirectory(prefix='ct01-wheel-', dir=CHECKS) as temp:
            corrupt = Path(temp) / 'corrupt.whl'
            with zipfile.ZipFile(corrupt, 'w') as dst:
                for name, data in files.items():
                    dst.writestr(name, data)
            self.setup.inspect_wheel(corrupt, item)
            with zipfile.ZipFile(corrupt, 'w') as dst:
                for name, data in files.items():
                    dst.writestr(name, data + b'\n# altered\n' if name == 'fixture/__init__.py' else data)
            with self.assertRaisesRegex(ValueError, 'RECORD content mismatch'):
                self.setup.inspect_wheel(corrupt, item)


if __name__ == '__main__':
    unittest.main()
