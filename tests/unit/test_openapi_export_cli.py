"""Unit tests for the zero-dependency `veronica export-openapi` CLI subcommand."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from veronica import cli
from veronica.openapi_schema import build_openapi_schema


REPO_ROOT = Path(__file__).resolve().parents[2]

_LOCAL_ABS_PATH_RE = re.compile(
    r'(?:/Users/|/home/|/root/|/private/var/|/var/folders/|[A-Za-z]:[\\/]+Users[\\/])'
)
_SECRET_LEAK_PATTERNS = (
    re.compile(r'\bsk-[A-Za-z0-9]{24,}\b'),
    re.compile(r'\bAKIA[0-9A-Z]{16}\b'),
    re.compile(r'\bghp_[A-Za-z0-9]{30,}\b'),
    re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
)
_EMAIL_PII_RE = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
_VALID_HTTP_METHODS = frozenset(('get', 'put', 'post', 'delete', 'options', 'head', 'patch', 'trace'))


def _canonical_sha256(doc: object) -> str:
    payload = json.dumps(
        doc,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False,
        allow_nan=False,
    ).encode('utf-8')
    return 'sha256:' + hashlib.sha256(payload).hexdigest()


def _collect_refs(node: object, out: list[str]) -> None:
    if isinstance(node, dict):
        ref = node.get('$ref')
        if isinstance(ref, str):
            out.append(ref)
        for val in node.values():
            _collect_refs(val, out)
    elif isinstance(node, list):
        for item in node:
            _collect_refs(item, out)


class OpenApiExportCliTests(unittest.TestCase):
    """Verify `export-openapi` stdout, atomic file output, compact mode, schema validity, and honesty metadata."""

    def test_stdout_export_pretty_matches_build_openapi_schema_and_digest(self) -> None:
        expected = build_openapi_schema()
        expected_text = json.dumps(
            expected,
            indent=2,
            sort_keys=False,
            ensure_ascii=False,
            allow_nan=False,
        ) + '\n'

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(['export-openapi'])

        self.assertEqual(rc, 0)
        raw = buf.getvalue()
        self.assertTrue(raw.endswith('\n'))
        self.assertFalse(raw.endswith('\n\n'))
        self.assertEqual(raw, expected_text)

        parsed = json.loads(raw)
        self.assertEqual(parsed, expected)
        self.assertEqual(list(parsed.keys()), list(expected.keys()))
        self.assertEqual(_canonical_sha256(parsed), _canonical_sha256(expected))

    def test_compact_export_stdout_and_file_preserve_digest_parity(self) -> None:
        expected = build_openapi_schema()
        expected_compact = json.dumps(
            expected,
            separators=(',', ':'),
            sort_keys=False,
            ensure_ascii=False,
            allow_nan=False,
        ) + '\n'
        expected_pretty = json.dumps(
            expected,
            indent=2,
            sort_keys=False,
            ensure_ascii=False,
            allow_nan=False,
        ) + '\n'

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(['export-openapi', '--compact'])

        self.assertEqual(rc, 0)
        raw = buf.getvalue()
        self.assertEqual(raw, expected_compact)
        self.assertEqual(len(raw.splitlines()), 1)
        self.assertLess(len(raw.encode('utf-8')), len(expected_pretty.encode('utf-8')))
        self.assertEqual(_canonical_sha256(json.loads(raw)), _canonical_sha256(expected))

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / 'compact' / 'openapi.min.json'
            status_buf = io.StringIO()
            with contextlib.redirect_stdout(status_buf):
                rc_file = cli.main(['export-openapi', '--compact', '--out', str(out_path)])

            self.assertEqual(rc_file, 0)
            self.assertTrue(out_path.is_file())
            file_bytes = out_path.read_bytes()
            self.assertEqual(file_bytes.decode('utf-8'), expected_compact)
            status = json.loads(status_buf.getvalue())
            self.assertTrue(status['ok'])
            self.assertTrue(status['compact'])
            self.assertEqual(status['openapi'], '3.1.0')
            self.assertEqual(status['bytes'], len(file_bytes))
            self.assertEqual(status['file_sha256'], 'sha256:' + hashlib.sha256(file_bytes).hexdigest())
            self.assertEqual(status['schema_sha256'], _canonical_sha256(expected))

    def test_out_flag_writes_atomically_creates_parents_and_rejects_symlinks(self) -> None:
        expected = build_openapi_schema()
        expected_digest = _canonical_sha256(expected)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_path = root / 'nested' / 'spec' / 'openapi.json'

            status_buf = io.StringIO()
            with contextlib.redirect_stdout(status_buf):
                rc = cli.main(['export-openapi', '--out', str(out_path)])

            self.assertEqual(rc, 0)
            self.assertTrue(out_path.is_file())
            self.assertFalse(out_path.is_symlink())
            # Zero leftover atomic temp files in target parent directory
            self.assertEqual([p.name for p in out_path.parent.iterdir()], ['openapi.json'])

            raw_bytes = out_path.read_bytes()
            raw_text = raw_bytes.decode('utf-8')
            self.assertTrue(raw_text.endswith('\n'))
            parsed = json.loads(raw_text)
            self.assertEqual(parsed, expected)
            self.assertEqual(_canonical_sha256(parsed), expected_digest)

            status = json.loads(status_buf.getvalue())
            self.assertTrue(status['ok'])
            self.assertFalse(status['compact'])
            self.assertEqual(status['openapi'], '3.1.0')
            self.assertEqual(status['out'], str(out_path))
            self.assertEqual(status['path_count'], len(expected['paths']))
            self.assertEqual(status['schema_count'], len(expected['components']['schemas']))
            self.assertEqual(status['bytes'], len(raw_bytes))
            self.assertEqual(status['file_sha256'], 'sha256:' + hashlib.sha256(raw_bytes).hexdigest())
            self.assertEqual(status['schema_sha256'], expected_digest)

            # Overwriting an existing file replaces cleanly with zero leftover temp files
            out_path.write_text('{"stale": true}\n', encoding='utf-8')
            overwrite_buf = io.StringIO()
            with contextlib.redirect_stdout(overwrite_buf):
                rc_overwrite = cli.main(['export-openapi', '--out', str(out_path)])
            self.assertEqual(rc_overwrite, 0)
            self.assertEqual([p.name for p in out_path.parent.iterdir()], ['openapi.json'])
            self.assertEqual(json.loads(out_path.read_text(encoding='utf-8')), expected)

            # Reject directory target, symlink file target, and symlink parent directory
            with self.assertRaisesRegex(ValueError, 'openapi-export-output-must-be-regular'):
                cli.main(['export-openapi', '--out', str(out_path.parent)])

            symlink_file = root / 'link.json'
            os.symlink(out_path, symlink_file)
            with self.assertRaisesRegex(ValueError, 'openapi-export-output-symlink-rejected'):
                cli.main(['export-openapi', '--out', str(symlink_file)])

            symlink_dir = root / 'link_dir'
            os.symlink(out_path.parent, symlink_dir)
            with self.assertRaisesRegex(ValueError, 'openapi-export-output-parent-symlink-rejected'):
                cli.main(['export-openapi', '--out', str(symlink_dir / 'escaped.json')])

    def test_exported_schema_openapi_3_1_0_validity_honest_maturity_and_zero_pii(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(['export-openapi'])
        self.assertEqual(rc, 0)
        raw = buf.getvalue()
        doc = json.loads(raw)

        # OpenAPI 3.1.0 core structure
        self.assertEqual(doc['openapi'], '3.1.0')
        self.assertIsInstance(doc['info'], dict)
        self.assertTrue(doc['info']['title'])
        self.assertTrue(doc['info']['version'])
        self.assertTrue(doc['info']['description'])

        components = doc['components']
        self.assertIsInstance(components['securitySchemes'], dict)
        self.assertGreater(len(components['securitySchemes']), 0)
        self.assertIsInstance(components['parameters'], dict)
        self.assertGreater(len(components['parameters']), 0)
        self.assertIsInstance(components['schemas'], dict)
        self.assertGreater(len(components['schemas']), 0)

        paths = doc['paths']
        self.assertIsInstance(paths, dict)
        self.assertGreaterEqual(len(paths), 150)
        for path_template, item in paths.items():
            self.assertTrue(path_template.startswith('/'), msg=f'Invalid OpenAPI path: {path_template}')
            self.assertIsInstance(item, dict)
            for key, op in item.items():
                if key == 'parameters':
                    self.assertIsInstance(op, list)
                    continue
                self.assertIn(key, _VALID_HTTP_METHODS, msg=f'Unexpected HTTP method {key} on {path_template}')
                self.assertIsInstance(op, dict)
                self.assertIn('responses', op, msg=f'Missing responses on {key.upper()} {path_template}')
                self.assertGreater(len(op['responses']), 0)

        # Every internal $ref resolves inside components
        refs: list[str] = []
        _collect_refs(doc, refs)
        self.assertGreater(len(refs), 0)
        for ref in refs:
            self.assertTrue(ref.startswith('#/components/'), msg=f'Unexpected $ref: {ref}')
            parts = ref[2:].split('/')
            self.assertEqual(len(parts), 3, msg=f'Malformed component $ref: {ref}')
            _, section, name = parts
            self.assertIn(name, components[section], msg=f'Unresolved $ref: {ref}')

        # Honest maturity metadata preserved unchanged
        maturity = doc['x-veronica-maturity']
        self.assertIs(maturity['formal_contract_gate_passed'], False)
        self.assertIs(maturity['application_dependency_lock_passed'], False)
        self.assertIs(maturity['platform_integration_gate_passed'], False)
        self.assertIs(maturity['deployment_qualified'], False)
        self.assertIs(maturity['production_approved'], False)
        self.assertEqual(maturity['r36_49_formal_status'], 'not_executed')
        self.assertEqual(maturity['original_parents_open'], 8600)

        # Zero local paths, credentials, internal milestone jargon, or PII in exported OpenAPI schema
        self.assertIsNone(_LOCAL_ABS_PATH_RE.search(raw))
        self.assertIsNone(_EMAIL_PII_RE.search(raw))
        self.assertIsNone(
            re.search(r'\b(?:BP\d+\w*|AP\d+\w*|B0\d+\w*|Option A\d+|ap00)\b', raw, re.IGNORECASE),
            msg='Exported OpenAPI specification must remain human-readable without internal milestone codes',
        )
        for pat in _SECRET_LEAK_PATTERNS:
            self.assertIsNone(pat.search(raw))

    def test_subprocess_cli_module_invocation_is_zero_dep_and_deterministic(self) -> None:
        env = dict(os.environ)
        env['PYTHONPATH'] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'spec' / 'contract' / 'source_inputs'}"
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        proc = subprocess.run(
            [sys.executable, '-B', '-m', 'veronica.cli', 'export-openapi', '--compact'],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertEqual(proc.stderr, '')
        parsed = json.loads(proc.stdout)
        self.assertEqual(_canonical_sha256(parsed), _canonical_sha256(build_openapi_schema()))


if __name__ == '__main__':
    unittest.main()
