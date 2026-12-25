"""Unit tests for Veronica Phase B continuous video replay manifest and RFC 9110 Range helpers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from veronica.computer_replay import (
    build_replay_manifest,
    parse_http_byte_range,
    stream_file_range,
)


class ComputerReplayTests(unittest.TestCase):
    def test_parse_http_byte_range_rfc9110_cases(self) -> None:
        self.assertEqual(parse_http_byte_range(None, 1000), ('full', 0, 999))
        self.assertEqual(parse_http_byte_range('bytes=0-', 1000), ('partial', 0, 999))
        self.assertEqual(parse_http_byte_range('bytes=100-249', 1000), ('partial', 100, 249))
        self.assertEqual(parse_http_byte_range('bytes=-64', 1000), ('partial', 936, 999))
        self.assertEqual(parse_http_byte_range('bytes=900-5000', 1000), ('partial', 900, 999))
        self.assertEqual(parse_http_byte_range('bytes=1000-1200', 1000), ('unsatisfiable', 0, 0))
        self.assertEqual(parse_http_byte_range('bytes=300-200', 1000), ('unsatisfiable', 0, 0))
        # Strict ASCII decimal digits only (P2-1): reject signs and underscores
        self.assertEqual(parse_http_byte_range('bytes=+2-4', 1000), ('unsatisfiable', 0, 0))
        self.assertEqual(parse_http_byte_range('bytes=1_0-', 1000), ('unsatisfiable', 0, 0))
        self.assertEqual(parse_http_byte_range('bytes=-+5', 1000), ('unsatisfiable', 0, 0))
        # Multi-range falls back to full 200
        self.assertEqual(parse_http_byte_range('bytes=0-10, 20-30', 1000), ('full', 0, 999))
        # If-Range mismatch or weak ETag forces full 200 (RFC 9110 §13.1.5)
        self.assertEqual(
            parse_http_byte_range('bytes=0-10', 1000, if_range='"old"', etag='"new"'),
            ('full', 0, 999),
        )
        self.assertEqual(
            parse_http_byte_range('bytes=0-10', 1000, if_range='W/"same"', etag='W/"same"'),
            ('full', 0, 999),
        )
        self.assertEqual(
            parse_http_byte_range('bytes=0-10', 1000, if_range='"same"', etag='"same"'),
            ('partial', 0, 10),
        )

    def test_stream_file_range_yields_exact_slice(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'sample.webm'
            data = bytes(range(256)) * 4
            p.write_bytes(data)
            got = b''.join(stream_file_range(str(p), 50, 310, chunk_size=37))
            self.assertEqual(got, data[50:311])

    def test_build_replay_manifest_inserts_human_control_gap_and_maps_chapters(self) -> None:
        recordings = [
            {
                'recording_id': 'rec_01',
                'state': 'ready',
                'slot': 'full',
                'surface': 'desktop_display',
                'mime_type': 'video/webm',
                'codec': 'vp8',
                'width': 1280,
                'height': 720,
                'duration_ms': 10000,
                'size_bytes': 120000,
                'complete': 1,
                'started_at': 1000.0,
                'media_started_at': 1000.0,
            },
            {
                'recording_id': 'rec_02',
                'state': 'ready',
                'slot': 'full',
                'surface': 'desktop_display',
                'mime_type': 'video/webm',
                'codec': 'vp8',
                'width': 1280,
                'height': 720,
                'duration_ms': 8000,
                'size_bytes': 95000,
                'complete': 1,
                'started_at': 1025.0,
                'media_started_at': 1025.0,
            },
        ]
        events = [
            {'event_id': 'e1', 'seq': 1, 'kind': 'tool.started', 'summary': 'Open Baidu', 'created_at': 1002.5},
            {'event_id': 'e2', 'seq': 2, 'kind': 'control.acquired', 'summary': 'Human took control', 'created_at': 1012.0},
            {'event_id': 'e3', 'seq': 3, 'kind': 'tool.started', 'summary': 'Extract data', 'created_at': 1027.0},
        ]
        m = build_replay_manifest('sess-1', recordings, events)
        self.assertEqual(m['mode'], 'video')
        self.assertEqual(len(m['segments']), 3)
        self.assertEqual(m['segments'][0]['kind'], 'video')
        self.assertEqual(m['segments'][1]['kind'], 'gap')
        self.assertEqual(m['segments'][1]['reason'], 'human_control')
        self.assertEqual(m['segments'][1]['duration_ms'], 15000)
        self.assertEqual(m['segments'][2]['kind'], 'video')
        self.assertEqual(m['segments'][2]['start_ms'], 25000)
        self.assertEqual(m['duration_ms'], 33000)

        ch_by_id = {c['event_id']: c for c in m['chapters']}
        self.assertEqual(ch_by_id['e1']['offset_ms'], 2500)
        self.assertEqual(ch_by_id['e1']['recording_id'], 'rec_01')
        self.assertEqual(ch_by_id['e3']['offset_ms'], 27000)
        self.assertEqual(ch_by_id['e3']['local_offset_ms'], 2000)
        self.assertEqual(ch_by_id['e3']['recording_id'], 'rec_02')

    def test_build_replay_manifest_pairs_composite_browser_shell_code_file_chapters(self) -> None:
        recordings = [
            {
                'recording_id': 'rec_comp',
                'state': 'ready',
                'slot': 'full',
                'surface': 'desktop_display',
                'mime_type': 'video/webm',
                'codec': 'vp8',
                'width': 1280,
                'height': 720,
                'duration_ms': 20000,
                'size_bytes': 250000,
                'complete': 1,
                'started_at': 2000.0,
                'media_started_at': 2000.0,
            }
        ]
        events = [
            {
                'event_id': 'e1',
                'seq': 1,
                'kind': 'tool.started',
                'summary': 'Open browser: https://cn.bing.com',
                'created_at': 2001.0,
                'payload': {
                    'call_id': 'c1',
                    'tool_name': 'sandbox_browser_open',
                    'args': {'url': 'https://cn.bing.com'},
                },
            },
            {
                'event_id': 'e2',
                'seq': 2,
                'kind': 'tool.completed',
                'summary': 'Completed: sandbox_browser_open',
                'created_at': 2004.0,
                'payload': {'call_id': 'c1', 'tool_name': 'sandbox_browser_open'},
            },
            {
                'event_id': 'e3',
                'seq': 3,
                'kind': 'tool.started',
                'summary': 'Run command: ls -la /mnt/user-data',
                'created_at': 2006.0,
                'payload': {
                    'call_id': 'c2',
                    'tool_name': 'sandbox_exec',
                    'args': {'command': 'ls -la /mnt/user-data'},
                },
            },
            {
                'event_id': 'e4',
                'seq': 4,
                'kind': 'tool.completed',
                'summary': 'Completed: sandbox_exec',
                'created_at': 2010.0,
                'payload': {
                    'call_id': 'c2',
                    'tool_name': 'sandbox_exec',
                    'output': '{"exit_code": 0, "stdout": "outputs/\\nworkspace/"}',
                },
            },
            {
                'event_id': 'e5',
                'seq': 5,
                'kind': 'tool.started',
                'summary': 'Run Python: print(1+1)',
                'created_at': 2011.0,
                'payload': {
                    'call_id': 'c3',
                    'tool_name': 'sandbox_python',
                    'args': {'code': 'print(1+1)'},
                },
            },
            {
                'event_id': 'e6',
                'seq': 6,
                'kind': 'tool.completed',
                'summary': 'Completed: sandbox_python',
                'created_at': 2015.0,
                'payload': {
                    'call_id': 'c3',
                    'tool_name': 'sandbox_python',
                    'output': {'exit_code': 0, 'stdout': '2'},
                },
            },
            {
                'event_id': 'e7',
                'seq': 7,
                'kind': 'tool.started',
                'summary': 'Write file: /mnt/user-data/outputs/report.md',
                'created_at': 2016.0,
                'payload': {
                    'call_id': 'c4',
                    'tool_name': 'sandbox_write_file',
                    'args': {'path': '/mnt/user-data/outputs/report.md'},
                },
            },
            {
                'event_id': 'e8',
                'seq': 8,
                'kind': 'tool.completed',
                'summary': 'Completed: sandbox_write_file',
                'created_at': 2017.0,
                'payload': {'call_id': 'c4', 'tool_name': 'sandbox_write_file'},
            },
            {
                'event_id': 'e9',
                'seq': 9,
                'kind': 'file.changed',
                'summary': 'Saved /mnt/user-data/outputs/report.md',
                'created_at': 2017.2,
                'payload': {'path': '/mnt/user-data/outputs/report.md', 'tool_name': 'sandbox_write_file'},
            },
        ]
        m = build_replay_manifest('sess-comp', recordings, events)
        self.assertEqual(m['mode'], 'video')
        # 4 paired chapters (duplicate file.changed immediately after sandbox_write_file deduplicated)
        self.assertEqual(len(m['chapters']), 4)

        b_ch, sh_ch, py_ch, f_ch = m['chapters']
        self.assertEqual(b_ch['call_id'], 'c1')
        self.assertEqual(b_ch['surface'], 'browser')
        self.assertEqual((b_ch['offset_ms'], b_ch['end_offset_ms']), (1000, 4000))
        self.assertEqual(sh_ch['call_id'], 'c2')
        self.assertEqual(sh_ch['surface'], 'shell')
        self.assertEqual((sh_ch['offset_ms'], sh_ch['end_offset_ms']), (6000, 10000))
        self.assertEqual(sh_ch['command'], 'ls -la /mnt/user-data')
        self.assertEqual(sh_ch['stdout'], 'outputs/\nworkspace/')
        self.assertEqual(sh_ch['exit_code'], 0)
        self.assertEqual(py_ch['call_id'], 'c3')
        self.assertEqual(py_ch['surface'], 'code')
        self.assertEqual(py_ch['code'], 'print(1+1)')
        self.assertEqual(py_ch['stdout'], '2')
        self.assertEqual(f_ch['call_id'], 'c4')
        self.assertEqual(f_ch['surface'], 'file')
        self.assertEqual(f_ch['path'], '/mnt/user-data/outputs/report.md')

    def test_build_replay_manifest_gracefully_reports_pending_recording(self) -> None:
        m = build_replay_manifest(
            'sess-2',
            [{'recording_id': 'rec_p', 'state': 'finalizing', 'size_bytes': 0}],
            [
                {'event_id': 'e1', 'seq': 1, 'kind': 'tool.started', 'summary': 'A', 'created_at': 100.0},
                {'event_id': 'e2', 'seq': 2, 'kind': 'tool.completed', 'summary': 'B', 'created_at': 101.0},
            ],
        )
        self.assertEqual(m['mode'], 'event_timeline')
        self.assertTrue(m['has_pending_recording'])


if __name__ == '__main__':
    unittest.main()
