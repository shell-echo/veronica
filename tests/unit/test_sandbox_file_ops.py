import base64
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

from veronica.adapters.store_boundary import SqliteAgentStoreBundle
from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher
from veronica.adapters.sandbox_file_ops import execute_file_op, prepare_request


class FileOperationsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = '/mnt/user-data/outputs/report.md'
        self.local = self.root / 'outputs/report.md'
        self.ledger = SqliteAgentStoreBundle(self.root)
        self.addCleanup(self.ledger.close)
        self.calls = 0
        self.timeout = False

    def run_command(self, command, **kwargs):
        self.calls += 1
        tokens = shlex.split(command)
        self.assertEqual(tokens[:4], ['python3', '-B', '-I', '-c'])
        tokens[4] = tokens[4].replace("root='/mnt/user-data'", f'root={str(self.root)!r}')
        proc = subprocess.run(tokens, capture_output=True, text=True, check=True, timeout=5)
        if self.timeout:
            raise TimeoutError()
        return {'exec': {'result': {'exit_code': 0, 'stdout': proc.stdout}}}

    def op(self, tool='write_file', call='id', **kwargs):
        req = prepare_request('sandbox_' + tool, dict(path=self.path, **kwargs))
        return execute_file_op(req, self.run_command, ledger=self.ledger,
                               session=('t', 's'), call_id=call)

    def test_replay_and_timeout(self):
        start = self.op(content='中')
        args = dict(append=True, content='\n🎉', expected_sha256=start['sha256'])
        first = self.op(**args)
        self.assertEqual(self.op(**args), first)
        self.assertEqual(self.calls, 2)
        with self.assertRaisesRegex(ValueError, 'call-id-conflict'):
            self.op(**dict(args, content='different'))
        second = self.op(call='b', append=True, expected_size=first['size'], content='结束')
        data = '中\n🎉结束'.encode()
        self.assertEqual(self.local.read_bytes(), data)
        self.assertEqual(second['sha256'], hashlib.sha256(data).hexdigest())
        pages = bytearray()
        while True:
            page = self.op('read_file', offset=len(pages), limit=2)
            pages.extend(base64.b64decode(page['content_base64']))
            self.assertEqual(page['next_offset'], len(pages))
            self.assertEqual(page['total_size'], len(data))
            self.assertEqual(page['sha256'], second['sha256'])
            if page['eof']:
                break
        self.assertEqual(pages, data)
        self.timeout = True
        args = dict(call='lost', append=True, expected_size=len(data), content='!')
        with self.assertRaises(TimeoutError):
            self.op(**args)
        with self.assertRaisesRegex(ValueError, 'unknown'):
            self.op(**args)
        self.assertEqual(self.local.read_bytes(), data + b'!')

    def test_escaped_page_keeps_cursor(self):
        self.op(content='\n' * 4096)
        def file_op(req, call_id):
            return execute_file_op(req, self.run_command, ledger=self.ledger, session=('t', 's'), call_id=call_id)
        dispatch = build_autonomous_tool_dispatcher(sandbox_ops={'file_op': file_op}, enable_sandbox=True,
                                                     on_plan_update=dict, fallback_executor=self.fail)
        page = dispatch('sandbox_read_file', dict(path=self.path, limit=4096))
        self.assertTrue(page['eof'])
        self.assertEqual(page['next_offset'], 4096)
        self.assertEqual(base64.b64decode(page['content_base64']), b'\n' * 4096)

    def test_exact_edit_and_conflicts(self):
        start = self.op(content='aaa章')
        for old in ('aa', 'missing'):
            result = self.op('str_replace', old_str=old, new_str='x', expected_sha256=start['sha256'])
            self.assertEqual(result['error'], 'sandbox-file-non-unique-match')
        self.assertEqual(self.local.read_text(), 'aaa章')
        self.assertTrue(self.op('str_replace', old_str='章', new_str='页', expected_sha256=start['sha256'])['ok'])
        self.assertFalse(self.op('str_replace', old_str='页', new_str='x', expected_sha256=start['sha256'])['ok'])
        self.assertFalse(self.op(append=True, content='x', expected_sha256=start['sha256'])['ok'])
        self.assertEqual(self.local.read_text(), 'aaa页')
        with self.assertRaises(ValueError):
            self.op('str_replace', old_str='', new_str='x', expected_sha256=start['sha256'])
        with self.assertRaises(ValueError):
            self.op(append=True, content='x')
        with self.assertRaises(ValueError):
            self.op(content='中' * 5500)

    def test_paths_symlinks_and_fifo(self):
        for path in ('/mnt/user-data/workspace/../outputs/a', '/mnt/user-data/uploads/a', '/tmp/a'):
            with self.assertRaises(ValueError):
                prepare_request('sandbox_write_file', dict(path=path, content='x'))
        self.local.parent.mkdir()
        os.mkfifo(self.local)
        self.assertFalse(self.op(content='hello')['ok'])
        self.local.unlink()
        self.local.parent.rmdir()
        self.local.parent.symlink_to(self.root)
        self.assertFalse(self.op(content='hello')['ok'])
        self.assertFalse((self.root / 'report.md').exists())

    def test_oversized_workspace_replacement(self):
        from unittest.mock import patch
        from veronica.adapters.sandbox_file_worker import operate
        self.local.parent.mkdir()
        for path, size in [(self.local.parent / 'large', 65), (self.local, 2)]:
            with path.open('wb') as fh:
                fh.truncate(size * 1024 * 1024)
        with patch('os.listdir', return_value=['large', self.local.name]):
            with self.assertRaisesRegex(ValueError, 'session-quota'):
                operate(dict(operation='write', path=self.path, content='new'), self.root)
        self.assertEqual(self.local.stat().st_size, 2 * 1024 * 1024)
