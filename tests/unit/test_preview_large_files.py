"""Comprehensive regression & boundary tests for large/ultra-large file preview, editing, and sharing."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import sqlite3
import struct
import sys
import tempfile
import threading
import time
import unittest
import zlib

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.preview_derived_store import (
    EncryptedChunkedDerivedStore,
    MANIFEST_PAGE_ENTRIES,
    SessionGenerationKeyStore,
    _fast_xor,
)
from veronica.adapters.sandbox_boundary import (
    MAX_CHUNKED_FILE_WRITE_BYTES,
    MAX_FILE_WRITE_BYTES,
    ShellEchoSandboxAdapter,
)
from veronica.preview_contract import (
    HARD_MAX_FILE_BYTES,
    HARD_MAX_PAGES,
    PreviewSource,
    SourceSnapshot,
    StreamedSourceHandle,
    TenantPreviewPolicy,
)
from veronica.preview_formats import (
    StreamingContentScanner,
    align_utf8_window_slice,
    check_content_safety,
    read_delimited_window_streaming,
    search_stream_literal,
    validate_png_bytes,
)
from veronica.preview_service import (
    PreparedRangeStream,
    PreviewForbiddenError,
    PreviewService,
)
from veronica.preview_share_service import PreviewShareService
from veronica.preview_worker_service import (
    IsolatedLocalConversionWorker,
    RemotePreviewWorkerClient,
    WorkerStageStore,
    create_preview_worker_server,
    decode_vpwg_frame_stream,
    encode_vpwg_frame,
    sign_worker_dispatch_headers,
)


def _make_valid_png(width: int = 8, height: int = 8, rgb: tuple[int, int, int] = (20, 120, 220)) -> bytes:
    """Build a valid minimal PNG with proper IHDR/IDAT/IEND chunks and CRCs."""
    def _chunk(ctype: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        return struct.pack('>I', len(payload)) + ctype + payload + struct.pack('>I', crc)

    raw_rows = bytearray()
    row = bytes(rgb) * width
    for _ in range(height):
        raw_rows.append(0)  # filter type 0
        raw_rows.extend(row)
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr) + _chunk(b'IDAT', zlib.compress(bytes(raw_rows))) + _chunk(b'IEND', b'')


def _make_simple_pdf(num_pages: int = 6) -> bytes:
    """Generate a valid minimal multi-page PDF with pure Python stdlib."""
    objs: list[bytes] = []
    # 1: Catalog, 2: Pages
    kids = ' '.join(f'{3 + i * 2} 0 R' for i in range(num_pages))
    objs.append(b'<< /Type /Catalog /Pages 2 0 R >>')
    objs.append(f'<< /Type /Pages /Kids [{kids}] /Count {num_pages} >>'.encode('ascii'))
    for i in range(num_pages):
        page_num = i + 1
        content = f'BT /F1 18 Tf 72 700 Td (Veronica Page {page_num}) Tj ET'.encode('ascii')
        objs.append(
            f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {4 + i * 2} 0 R >>'.encode('ascii')
        )
        objs.append(
            f'<< /Length {len(content)} >>\nstream\n'.encode('ascii') + content + b'\nendstream'
        )
    out = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = [0]
    for idx, body in enumerate(objs, 1):
        offsets.append(len(out))
        out.extend(f'{idx} 0 obj\n'.encode('ascii'))
        out.extend(body)
        out.extend(b'\nendobj\n')
    xref_pos = len(out)
    out.extend(f'xref\n0 {len(objs) + 1}\n0000000000 65535 f \n'.encode('ascii'))
    for off in offsets[1:]:
        out.extend(f'{off:010d} 00000 n \n'.encode('ascii'))
    out.extend(
        f'trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n'.encode('ascii')
    )
    return bytes(out)


class _DummyRuntime:
    def lifecycle_state(self) -> str:
        return 'RUNNING'

    def health(self) -> dict:
        return {'ok': True}


class LargeFilePreviewUpgradeTests(unittest.TestCase):
    def test_fast_xor_and_segmented_manifest_range_seek_and_erasure_fence(self) -> None:
        # 1. Byte-identical parity across awkward lengths
        for n in (0, 1, 2, 7, 15, 16, 31, 32, 1023, 4097):
            a = os.urandom(n)
            b = os.urandom(n)
            slow = bytes(x ^ y for x, y in zip(a, b))
            self.assertEqual(_fast_xor(a, b), slow)

        # 2. Segmented manifest pages (> MANIFEST_PAGE_ENTRIES chunks) + O(1) cross-page range seek
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            keys = SessionGenerationKeyStore(root / 'keys.sqlite')
            store = EncryptedChunkedDerivedStore(root / 'derived', keys, chunk_size=4096)
            try:
                num_chunks = MANIFEST_PAGE_ENTRIES + 45
                payload = os.urandom(num_chunks * 4096 + 333)
                gen = keys.current_generation('t1', 'session:s1')

                def _chunks():
                    for i in range(0, len(payload), 1500):
                        yield payload[i:i + 1500]

                fed = bytearray()
                info = store.put_chunked_stream(
                    tenant_id='t1',
                    scope_id='session:s1',
                    generation=gen,
                    object_key='large:bin',
                    chunks=_chunks(),
                    max_bytes=len(payload),
                    expected_total_bytes=len(payload),
                    metadata={'format': 'binary'},
                    chunk_size_override=4096,
                    on_chunk_plaintext=fed.extend,
                    finalize_check=lambda total, sha: {'verified_len': total, 'sha': sha},
                )
                self.assertEqual(bytes(fed), payload)
                self.assertEqual(info['total_bytes'], len(payload))
                self.assertEqual(info['chunk_count'], num_chunks + 1)

                # Confirm multiple manifest pages were created
                pg_cnt = store._conn.execute(
                    'SELECT COUNT(*) FROM chunked_manifest_pages WHERE object_id = ?',
                    (info['object_id'],),
                ).fetchone()[0]
                self.assertGreaterEqual(pg_cnt, 2)

                # Cross-page Range read spanning manifest page boundary
                boundary = MANIFEST_PAGE_ENTRIES * 4096
                r_start = boundary - 177
                r_end = boundary + 2345
                got = b''.join(
                    store.read_verified_range(
                        tenant_id='t1', scope_id='session:s1', generation=gen,
                        object_id=info['object_id'], start=r_start, end=r_end,
                    )
                )
                self.assertEqual(got, payload[r_start:r_end + 1])

                # Tail range read
                t_got = b''.join(
                    store.read_verified_range(
                        tenant_id='t1', scope_id='session:s1', generation=gen,
                        object_id=info['object_id'], start=len(payload) - 500, end=len(payload) - 1,
                    )
                )
                self.assertEqual(t_got, payload[-500:])

                # Erasure mid-stream fails closed and purges partial state
                def _erasing_chunks():
                    yield b'hello world' * 10
                    keys.erase_scope('t1', 'session:s1')
                    yield b'more bytes' * 10

                with self.assertRaises(PermissionError):
                    store.put_chunked_stream(
                        tenant_id='t1', scope_id='session:s1', generation=gen,
                        object_key='late:obj', chunks=_erasing_chunks(),
                        max_bytes=1024 * 1024, metadata={'format': 'text'},
                    )
                # Previously stored manifest pages are purged
                leftover = store._conn.execute(
                    'SELECT COUNT(*) FROM chunked_manifest_pages WHERE tenant_id = ? AND scope_id = ?',
                    ('t1', 'session:s1'),
                ).fetchone()[0]
                self.assertEqual(leftover, 0)
            finally:
                store.close()
                keys.close()

    def test_streaming_content_scanner_chunk_split_and_honest_outcomes(self) -> None:
        # 1. Split PEM private key > 512 bytes across chunks
        pem = b'-----BEGIN RSA PRIVATE KEY-----\n' + (b'MIIEpAIBAAKCAQEA' * 50) + b'\n-----END RSA PRIVATE KEY-----\n'
        sc = StreamingContentScanner('text', subject='subj-1')
        for i in range(0, len(pem), 7):
            sc.feed(pem[i:i + 7])
        outcome, reason, _, _ = sc.finalize(expected_bytes=len(pem))
        self.assertEqual(outcome, 'failed')
        self.assertEqual(reason, 'bp03r3-blocked-signature')

        # 2. Streamed HTML returns honest unresolved (never fake passed/interactive) + split secret fails
        sc_html = StreamingContentScanner('html', subject='subj-html')
        sc_html.feed(b'<html><body><scr')
        sc_html.feed(b'ipt>alert(1)</script></body></html>')
        h_out, h_reason, _, _ = sc_html.finalize()
        self.assertEqual(h_out, 'unresolved')
        self.assertEqual(h_reason, 'large-markup-closure-unverified')

        sc_split_tok = StreamingContentScanner('text', subject='subj-tok')
        sc_split_tok.feed(b'prefix AKIAIOS')
        sc_split_tok.feed(b'FODNN7EXAMPLE suffix')
        self.assertEqual(sc_split_tok.finalize()[0], 'failed')

        # 3. Confirmed failed is NOT overridden by timeout
        sc_sticky = StreamingContentScanner('text', subject='subj-sticky', timeout_seconds=0.5)
        sc_sticky.feed(b'prefix AKIAIOSFODNN7EXAMPLE suffix')
        sc_sticky._timed_out = True
        s_out, s_reason, _, _ = sc_sticky.finalize()
        self.assertEqual(s_out, 'failed')
        self.assertNotIn('timeout', s_reason)

        # 4. Large JSON (> 2 MiB) returns honest unresolved
        big_json = b'[' + b'1,' * (1_100_000) + b'2]'
        self.assertGreater(len(big_json), 2 * 1024 * 1024)
        j_out, j_reason, _ = check_content_safety(big_json, 'json', subject='big-json')
        self.assertEqual(j_out, 'unresolved')
        self.assertEqual(j_reason, 'large-json-structure-unvalidated')

        # 5. PNG structural validation + non-PNG/media honest unresolved
        good_png = _make_valid_png(12, 10)
        self.assertTrue(validate_png_bytes(good_png))
        self.assertEqual(check_content_safety(good_png, 'image', subject='img-ok')[0], 'passed')
        bad_png = bytearray(good_png)
        bad_png[-1] ^= 0xFF
        self.assertFalse(validate_png_bytes(bytes(bad_png)))
        self.assertEqual(check_content_safety(bytes(bad_png), 'image', subject='img-bad')[0], 'unresolved')
        self.assertEqual(check_content_safety(b'fake-video-bytes', 'video', subject='vid')[0], 'unresolved')
        self.assertEqual(check_content_safety(b'arbitrary-binary', 'binary', subject='bin')[0], 'unresolved')

    def test_vpwg01_strict_frame_decode_and_rejections(self) -> None:
        p1 = _make_valid_png(8, 6, (255, 0, 0))
        p2 = _make_valid_png(8, 6, (0, 255, 0))
        manifest = {
            'job_id': 'j1',
            'tenant_id': 't1',
            'attempt': 2,
            'policy_version': 0,
            'input_sha256': 'a' * 64,
            'dpi': 144,
            'pages': [
                {'page': 1, 'width': 8, 'height': 6, 'byte_len': len(p1), 'sha256': hashlib.sha256(p1).hexdigest(), 'text': 'hi'},
                {'page': 2, 'width': 8, 'height': 6, 'byte_len': len(p2), 'sha256': hashlib.sha256(p2).hexdigest(), 'text': ''},
            ],
        }
        frame = encode_vpwg_frame(manifest, [p1, p2])

        def _reader(data: bytes):
            pos = 0
            def _read(n: int) -> bytes:
                nonlocal pos
                chunk = data[pos:pos + n]
                pos += len(chunk)
                return chunk
            return _read

        dec_m, dec_pages = decode_vpwg_frame_stream(
            _reader(frame),
            expected_job_id='j1', expected_tenant_id='t1', expected_attempt=2,
            expected_policy_version=0, expected_input_sha256='a' * 64, expected_pages=[1, 2],
        )
        self.assertEqual(dec_m['job_id'], 'j1')
        self.assertEqual(len(dec_pages), 2)
        self.assertEqual(dec_pages[0][1], p1)

        # Reject bad magic
        with self.assertRaises(PermissionError):
            decode_vpwg_frame_stream(
                _reader(b'BADMAG' + frame[6:]),
                expected_job_id='j1', expected_tenant_id='t1', expected_attempt=2,
                expected_policy_version=0, expected_input_sha256='a' * 64, expected_pages=[1, 2],
            )
        # Reject trailing byte
        with self.assertRaises(PermissionError):
            decode_vpwg_frame_stream(
                _reader(frame + b'\x00'),
                expected_job_id='j1', expected_tenant_id='t1', expected_attempt=2,
                expected_policy_version=0, expected_input_sha256='a' * 64, expected_pages=[1, 2],
            )
        # Reject bool-as-int attempt
        bad_bool = dict(manifest, attempt=True)
        with self.assertRaises(PermissionError):
            decode_vpwg_frame_stream(
                _reader(encode_vpwg_frame(bad_bool, [p1, p2])),
                expected_job_id='j1', expected_tenant_id='t1', expected_attempt=1,
                expected_policy_version=0, expected_input_sha256='a' * 64, expected_pages=[1, 2],
            )
        # Reject duplicate/wrong page sequence
        with self.assertRaises(PermissionError):
            decode_vpwg_frame_stream(
                _reader(frame),
                expected_job_id='j1', expected_tenant_id='t1', expected_attempt=2,
                expected_policy_version=0, expected_input_sha256='a' * 64, expected_pages=[1, 1],
            )
        # Reject NaN in manifest
        nan_json = b'{"job_id":"j1","tenant_id":"t1","attempt":2,"policy_version":0,"input_sha256":"' + b'a' * 64 + b'","x":NaN,"pages":[]}'
        nan_frame = b'VPWG01' + len(nan_json).to_bytes(4, 'big') + nan_json
        with self.assertRaises(PermissionError):
            decode_vpwg_frame_stream(
                _reader(nan_frame),
                expected_job_id='j1', expected_tenant_id='t1', expected_attempt=2,
                expected_policy_version=0, expected_input_sha256='a' * 64, expected_pages=[],
            )
        # Reject corrupt PNG bytes
        bad_p1 = p1[:-1] + bytes([p1[-1] ^ 0xAA])
        bad_m = dict(manifest, pages=[
            {'page': 1, 'width': 8, 'height': 6, 'byte_len': len(bad_p1), 'sha256': hashlib.sha256(bad_p1).hexdigest(), 'text': ''},
            manifest['pages'][1],
        ])
        with self.assertRaises(PermissionError):
            decode_vpwg_frame_stream(
                _reader(encode_vpwg_frame(bad_m, [bad_p1, p2])),
                expected_job_id='j1', expected_tenant_id='t1', expected_attempt=2,
                expected_policy_version=0, expected_input_sha256='a' * 64, expected_pages=[1, 2],
            )

    def test_worker_stage_store_and_attempt_scoped_cancel_tombstone(self) -> None:
        # Attempt-scoped cancel tombstone set BEFORE registration immediately triggers cancel event
        w = IsolatedLocalConversionWorker(force_minimal=True)
        w.cancel_job(tenant_id='t1', job_id='j99', attempt=2)
        _, ev_att2 = w._register_cancel_event('t1', 'j99', 2)
        _, ev_att3 = w._register_cancel_event('t1', 'j99', 3)
        self.assertTrue(ev_att2.is_set())
        self.assertFalse(ev_att3.is_set())

        # WorkerStageStore isolation, LRU eviction, and close cleanup
        st = WorkerStageStore(max_total_bytes=100, ttl_seconds=60.0)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f1 = Path(tmp) / 'a.pdf'
                f2 = Path(tmp) / 'b.pdf'
                f1.write_bytes(b'x' * 60)
                f2.write_bytes(b'y' * 60)
                m1 = st.put_file(tenant_id='t1', scope_hash='sc1', input_sha256='a' * 64, src_path=f1, size=60)
                self.assertIsNotNone(st.resolve_path(stage_id=m1['stage_id'], tenant_id='t1', scope_hash='sc1', input_sha256='a' * 64))
                # Wrong scope cannot access stage
                self.assertIsNone(st.resolve_path(stage_id=m1['stage_id'], tenant_id='t1', scope_hash='sc2', input_sha256='a' * 64))
                # Adding 60B evicts first entry under 100B cap
                m2 = st.put_file(tenant_id='t1', scope_hash='sc1', input_sha256='b' * 64, src_path=f2, size=60)
                self.assertIsNone(st.resolve_path(stage_id=m1['stage_id'], tenant_id='t1', scope_hash='sc1', input_sha256='a' * 64))
                self.assertIsNotNone(st.resolve_path(stage_id=m2['stage_id'], tenant_id='t1', scope_hash='sc1', input_sha256='b' * 64))
                stage_dir = st._dir
        finally:
            st.close()
        self.assertFalse(stage_dir.exists())

    def test_remote_worker_streaming_binary_endpoints_e2e(self) -> None:
        secret = 'worker-test-secret-0123456789abcdef'
        worker = IsolatedLocalConversionWorker(force_minimal=False)
        srv = create_preview_worker_server(host='127.0.0.1', port=0, shared_secret=secret, worker=worker)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            client = RemotePreviewWorkerClient(base_url=f'http://127.0.0.1:{port}', shared_secret=secret, timeout_seconds=25.0)
            pdf = _make_simple_pdf(5)
            pdf_sha = hashlib.sha256(pdf).hexdigest()
            with tempfile.TemporaryDirectory() as tmp:
                pdf_path = Path(tmp) / 'sample.pdf'
                pdf_path.write_bytes(pdf)
                # 1. Stage PDF stream
                stg = client.stage_pdf_stream(
                    tenant_id='t1', scope_id='session:s1', job_id='j_stg', attempt=1,
                    policy_version=1, input_sha256=pdf_sha, file_path=pdf_path,
                )
                self.assertEqual(stg['input_sha256'], pdf_sha)
                # 2. Probe PDF stream
                probe = client.probe_file(
                    tenant_id='t1', job_id='j_prb', attempt=1, policy_version=1,
                    filename='sample.pdf', file_path=pdf_path, detected_format='pdf', input_sha256=pdf_sha,
                )
                self.assertTrue(probe['ok'])
                # 3. Render window via staged PDF if host has Poppler or macOS PDFKit
                if worker._caps['paths'].get('pdftoppm') or worker._caps['paths'].get('macos_swift'):
                    manifest, pages = client.render_pdf_window(
                        tenant_id='t1', scope_id='session:s1', job_id='j_win', attempt=1,
                        policy_version=1, input_sha256=pdf_sha, page_start=2, page_end=4,
                        dpi=48, stage_id=stg['stage_id'],
                    )
                    self.assertEqual([p[0] for p in pages], [2, 3, 4])
                    for _, png, _ in pages:
                        self.assertTrue(validate_png_bytes(png))
                    self.assertEqual(manifest['dpi'], 48)
                # 4. Malformed Content-Length returns HTTP 400 (not 500/crash)
                conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                conn.putrequest('POST', '/internal/v1/probe')
                conn.putheader('Content-Length', 'notanint')
                conn.endheaders()
                resp = conn.getresponse()
                resp.read()
                conn.close()
                self.assertEqual(resp.status, 400)
                # 5. Unsigned/tampered X-Veronica-Stage-Id rejected with 401
                bad_hdrs = sign_worker_dispatch_headers(
                    secret=secret, method='POST', path='/internal/v1/render-window', body=b'',
                    bound_headers={
                        'X-Veronica-Tenant-Id': 't1',
                        'X-Veronica-Scope-Hash': hashlib.sha256(b'session:s1').hexdigest()[:24],
                        'X-Veronica-Job-Id': 'j_tamper',
                        'X-Veronica-Attempt': '1',
                        'X-Veronica-Expires-At': str(int(time.time()) + 30),
                        'X-Veronica-Policy-Version': '1',
                        'X-Veronica-Input-Sha256': pdf_sha,
                        'X-Veronica-Page-Start': '1',
                        'X-Veronica-Page-End': '1',
                        'X-Veronica-Render-Dpi': '48',
                    },
                )
                bad_hdrs['X-Veronica-Stage-Id'] = stg['stage_id']
                bad_hdrs['Content-Length'] = '0'
                conn2 = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                conn2.request('POST', '/internal/v1/render-window', body=b'', headers=bad_hdrs)
                resp2 = conn2.getresponse()
                resp2.read()
                conn2.close()
                self.assertEqual(resp2.status, 401)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_utf8_window_slice_literal_search_and_streaming_csv(self) -> None:
        # 1. Multibyte UTF-8 (Chinese + Emoji) exact half-open non-overlapping concatenation
        full_text = '\ufeff' + ''.join(f'第{i}行 🚀 日志内容 alpha-BETA-{i}\n' for i in range(600))
        raw = full_text.encode('utf-8')
        def _slice(s: int, e: int) -> bytes:
            return raw[s:e + 1]

        rebuilt = []
        off = 0
        while off < len(raw):
            w = align_utf8_window_slice(_slice, len(raw), offset=off, limit=77, mode='window')
            rebuilt.append(w['text'])
            self.assertGreater(w['next_offset'], off)
            self.assertEqual(w['next_offset'], w['end_byte'])
            off = w['next_offset']
        self.assertEqual(''.join(rebuilt), full_text.lstrip('\ufeff'))

        # Head & tail
        tail = align_utf8_window_slice(_slice, len(raw), offset=0, limit=128, mode='tail')
        self.assertTrue(tail['eof'])
        self.assertTrue(tail['text'].endswith('alpha-BETA-599\n'))

        # 2. Cross-chunk literal search + ASCII fold + non-ASCII case-insensitive rejection
        def _iter_tiny(s: int, e: int):
            pos = s
            while pos <= e:
                yield raw[pos:min(e + 1, pos + 11)]
                pos += 11

        res = search_stream_literal(_iter_tiny, len(raw), query='ALPHA-beta-123', start_offset=0, case_sensitive=False)
        self.assertEqual(len(res['matches']), 1)
        self.assertTrue(res['eof'])
        with self.assertRaises(ValueError):
            search_stream_literal(_iter_tiny, len(raw), query='日志', case_sensitive=False)

        # 3. Streaming RFC 4180 CSV with multiline quoted cells & oversized record guard
        csv_bytes = (
            'id,name,note\n'
            '1,"Alice","line1\nline2,with comma"\n'
            '2,"Bob","ok"\n'
            '3,"Carol","end"\n'
        ).encode('utf-8')
        def _iter_csv(s: int, e: int):
            for i in range(s, e + 1, 13):
                yield csv_bytes[i:min(e + 1, i + 13)]

        c_win = read_delimited_window_streaming(_iter_csv, len(csv_bytes), delimiter=',', offset=0, limit=2)
        self.assertEqual(c_win['headers'], ['id', 'name', 'note'])
        self.assertEqual(len(c_win['rows']), 2)
        self.assertEqual(c_win['rows'][0][2]['display'], 'line1\nline2,with comma')
        self.assertTrue(c_win['has_more'])

        huge_csv = b'a,b\n1,"' + (b'x' * (600 * 1024)) + b'"\n'
        huge_res = read_delimited_window_streaming(lambda s, e: iter([huge_csv[s:e + 1]]), len(huge_csv), delimiter=',')
        self.assertTrue(huge_res.get('record_too_large'))

    def test_sandbox_chunked_writeback_transaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'mnt' / 'user-data'
            (root / 'workspace').mkdir(parents=True)

            # Build a fake ShellEchoSandboxAdapter executing commands against temp root remapping /mnt/user-data -> root
            client = ShellEchoSandboxAdapter(base_url='http://127.0.0.1:1', bearer_token='dummy-token-0123456789')
            exec_calls: list[dict] = []

            def _fake_exec(ws_id: str, command: str, **kwargs) -> dict:
                # Remap /mnt/user-data paths to isolated temp dir inside test harness only
                import subprocess
                patched_cmd = command.replace('/mnt/user-data', str(root))
                exec_calls.append({'ws_id': ws_id, 'len': len(command)})
                proc = subprocess.run(
                    ['sh', '-c', patched_cmd.replace('python3', sys.executable)],
                    capture_output=True, text=True, timeout=15,
                )
                return {
                    'result': {
                        'exit_code': proc.returncode,
                        'stdout': proc.stdout,
                        'stderr': proc.stderr,
                        'timed_out': False,
                    }
                }

            client.exec_in_workspace = _fake_exec  # type: ignore[method-assign]

            # 1. > 120 KiB write succeeds cleanly (far above legacy 44 KiB cap)
            big_payload = ('你好 Veronica Chunked!\n' * 8000).encode('utf-8')
            self.assertGreater(len(big_payload), 150 * 1024)
            self.assertGreater(len(big_payload), MAX_FILE_WRITE_BYTES)
            self.assertLessEqual(len(big_payload), MAX_CHUNKED_FILE_WRITE_BYTES)

            res = client.write_workspace_file_chunked('ws_1', '/mnt/user-data/workspace/big.txt', big_payload)
            self.assertEqual(res['bytes_written'], len(big_payload))
            target_file = root / 'workspace' / 'big.txt'
            self.assertEqual(target_file.read_bytes(), big_payload)
            self.assertTrue(len(exec_calls) > 2)

            # 2. CAS conflict rejects overwrite with stale version token and leaves zero temp files
            with self.assertRaises(Exception):
                client.write_workspace_file_chunked(
                    'ws_1', '/mnt/user-data/workspace/big.txt', b'overwrite',
                    expected_version_token='sbx:0000000000000000',
                )
            self.assertEqual(target_file.read_bytes(), big_payload)
            leftovers = [p.name for p in (root / 'workspace').iterdir() if p.name.startswith('.vrn-tx-')]
            self.assertEqual(leftovers, [])

            # 3. Read range & stat agree with committed file
            st = client.stat_workspace_file('ws_1', '/mnt/user-data/workspace/big.txt')
            self.assertTrue(st['exists'])
            self.assertEqual(st['size'], len(big_payload))
            sl = client.read_workspace_file_range('ws_1', '/mnt/user-data/workspace/big.txt', offset=100, length=50)
            self.assertEqual(base64.b64decode(sl['content_base64']), big_payload[100:150])

    def test_preview_service_and_share_large_file_stream_copy_and_routes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            large_text = ('Line %06d: veronica-needle-%04d\n' * 1)
            lines = [f'Line {i:06d}: 中文内容 target-{i % 1000:03d}\n' for i in range(90_000)]
            big_bytes = ''.join(lines).encode('utf-8')
            self.assertGreater(len(big_bytes), 2 * 1024 * 1024)

            def _sandbox_resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int):
                def _open():
                    for i in range(0, len(big_bytes), 256 * 1024):
                        yield big_bytes[i:i + 256 * 1024]
                return SourceSnapshot(
                    source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                    filename='huge.log',
                    declared_mime='text/plain',
                    byte_length=len(big_bytes),
                    version_token='sbx:abc1234567890000',
                    sha256='',
                    stream_handle=StreamedSourceHandle(
                        total_bytes=len(big_bytes),
                        header_bytes=big_bytes[:4096],
                        stream_factory=_open,
                    ),
                    supports_in_place_write=True,
                )

            svc = PreviewService(
                root,
                sandbox_resolver=_sandbox_resolver,
                action_authorizer=lambda **_: True,
            )
            share_svc = PreviewShareService(svc)
            try:
                # Enable external sharing with a 4 MiB total share quota
                svc.put_preview_policy(
                    tenant_id='t1',
                    principal_id='alice',
                    payload={
                        'expected_version': 0,
                        'policy': {
                            'max_file_bytes': 64 * 1024 * 1024,
                            'max_share_total_bytes': len(big_bytes) + 1024,
                            'allow_external_share': True,
                            'allow_public_link_share': True,
                        },
                    },
                )
                desc = svc.resolve_preview(
                    tenant_id='t1',
                    principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/huge.log'},
                )
                self.assertTrue(desc['representation']['truncated'])
                self.assertEqual(desc['render_mode'], 'windowed')
                self.assertIsNotNone(desc['text_window_url'])
                self.assertIsNotNone(desc['search_url'])
                d_id = desc['descriptor_id']

                # Text window & search
                win = svc.get_text_window(tenant_id='t1', principal_id='alice', descriptor_id=d_id, mode='tail', limit=512)
                self.assertTrue(win['eof'])
                self.assertIn('Line 089999:', win['text'])
                hits = svc.search_text(tenant_id='t1', principal_id='alice', descriptor_id=d_id, query='target-777', max_matches=5)
                self.assertEqual(len(hits['matches']), 5)

                # Create share via stream_copy (no full RAM copy)
                created = share_svc.create_share(
                    tenant_id='t1',
                    principal_id='alice',
                    payload={
                        'session_id': 's1',
                        'title': 'Large Log Share',
                        'visibility': 'public_link',
                        'expires_in_seconds': 3600,
                        'items': [{'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/huge.log'}],
                    },
                )
                tok = created['share_token']
                pub_view = share_svc.get_public_share_view(token=tok)
                item_id = pub_view['items'][0]['item_id']

                sh_win = share_svc.get_shared_item_text_window(token=tok, item_id=item_id, mode='head', limit=256)
                self.assertTrue(sh_win['bof'])
                self.assertIn('Line 000000:', sh_win['text'])
                sh_hits = share_svc.search_shared_item_text(token=tok, item_id=item_id, query='target-005', max_matches=2)
                self.assertEqual(len(sh_hits['matches']), 2)

                # Quota enforcement: 2x items exceeds max_share_total_bytes
                with self.assertRaises(PreviewForbiddenError):
                    share_svc.create_share(
                        tenant_id='t1',
                        principal_id='alice',
                        payload={
                            'session_id': 's1',
                            'title': 'Too Big Share',
                            'visibility': 'public_link',
                            'expires_in_seconds': 3600,
                            'items': [
                                {'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/huge.log'},
                                {'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/huge.log'},
                            ],
                        },
                    )

                # Derived page two-phase publish, read, invalidate, purge
                gen = svc.keys.current_generation('t1', 'session:s1')
                png = _make_valid_png(6, 6)
                ok_put = svc.derived.put_derived_page(
                    cache_key='ck_test', page_num=1, variant='full',
                    tenant_id='t1', scope_id='session:s1', generation=gen,
                    source_key='sandbox:s1:/a.pdf', source_version_token='v1', source_seq=1,
                    render_profile='dpi=144', mime_type='image/png', data=png, width=6, height=6,
                )
                self.assertTrue(ok_put)
                # Second competing write with same key is idempotently accepted while preserving valid row
                ok_dup = svc.derived.put_derived_page(
                    cache_key='ck_test', page_num=1, variant='full',
                    tenant_id='t1', scope_id='session:s1', generation=gen,
                    source_key='sandbox:s1:/a.pdf', source_version_token='v1', source_seq=1,
                    render_profile='dpi=144', mime_type='image/png', data=png, width=6, height=6,
                )
                self.assertTrue(ok_dup)
                got_pg = svc.derived.get_derived_page(
                    cache_key='ck_test', page_num=1, variant='full',
                    tenant_id='t1', scope_id='session:s1', generation=gen,
                )
                self.assertIsNotNone(got_pg)
                self.assertEqual(got_pg['data'], png)
                svc.derived.invalidate_scope_source(tenant_id='t1', scope_id='session:s1', source_key='sandbox:s1:/a.pdf')
                self.assertIsNone(
                    svc.derived.get_derived_page(
                        cache_key='ck_test', page_num=1, variant='full',
                        tenant_id='t1', scope_id='session:s1', generation=gen,
                    )
                )

                # Cascade revoke immediately blocks shared window access
                share_svc.cascade_revoke_for_session(tenant_id='t1', session_id='s1', reason='test')
                with self.assertRaises(Exception):
                    share_svc.get_shared_item_text_window(token=tok, item_id=item_id, mode='head', limit=64)
            finally:
                svc.close()

    def test_policy_fail_closed_and_asgi_range_disconnect_closes_lease(self) -> None:
        # Fail-closed unimplemented high-risk toggles
        self.assertEqual(HARD_MAX_FILE_BYTES, 4 * 1024 * 1024 * 1024)
        self.assertEqual(HARD_MAX_PAGES, 5000)
        with self.assertRaises(ValueError):
            TenantPreviewPolicy.from_payload({'enable_live_range_passthrough': True})
        with self.assertRaises(ValueError):
            TenantPreviewPolicy.from_payload({'allow_share_pinned_ref': True})

        # SQLite legacy schema migration smoke test against real `derived_index.sqlite` filename (P2-04)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / 'derived' / 'derived_index.sqlite'
            db_path.parent.mkdir(parents=True)
            conn = sqlite3.connect(str(db_path))
            conn.execute(
                'CREATE TABLE chunked_objects (object_id TEXT PRIMARY KEY, tenant_id TEXT, scope_id TEXT, generation INTEGER, source_key TEXT, total_bytes INTEGER, total_sha256 TEXT, chunk_size INTEGER, manifest_sealed BLOB, metadata_json TEXT, invalidated INTEGER DEFAULT 0, created_at REAL)'
            )
            conn.execute(
                'CREATE TABLE preview_jobs (job_id TEXT PRIMARY KEY, descriptor_id TEXT, tenant_id TEXT, scope_id TEXT, source_key TEXT, state TEXT, attempt INTEGER, converter_id TEXT, source_version_token TEXT, policy_version INTEGER, session_generation INTEGER, error_code TEXT, created_at REAL, updated_at REAL, capability_mode TEXT)'
            )
            conn.execute(
                'INSERT INTO chunked_objects (object_id, tenant_id, scope_id, generation, source_key, total_bytes, total_sha256, chunk_size, manifest_sealed, metadata_json, invalidated, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1.0)',
                ('chk_legacy', 't1', 'session:s1', 1, 'k', 0, 'a' * 64, 4096, b'x', '{}'),
            )
            conn.commit()
            conn.close()
            keys = SessionGenerationKeyStore(root / 'keys.sqlite')
            store = EncryptedChunkedDerivedStore(root / 'derived', keys)
            try:
                co_cols = {r[1] for r in store._conn.execute('PRAGMA table_info(chunked_objects)').fetchall()}
                pj_cols = {r[1] for r in store._conn.execute('PRAGMA table_info(preview_jobs)').fetchall()}
                self.assertIn('state', co_cols)
                self.assertIn('attempt_status', pj_cols)
                legacy_row = store._conn.execute("SELECT state FROM chunked_objects WHERE object_id = 'chk_legacy'").fetchone()
                self.assertEqual(str(legacy_row['state']), 'ready')
            finally:
                store.close()
                keys.close()

        # ASGI Range disconnect cancels/closes lease immediately even while chunk read is blocked (P1-15)
        closed_ev = threading.Event()
        release_ev = threading.Event()
        def _on_close() -> None:
            closed_ev.set()
            release_ev.set()

        def _blocking_gen():
            release_ev.wait(timeout=5.0)
            yield b'late-chunk'

        stream = PreparedRangeStream(
            status_code=206,
            headers=(('content-type', 'application/octet-stream'), ('content-length', '10')),
            chunks=_blocking_gen(),
            _on_close=_on_close,
        )

        class _MockResp:
            status_code = 206
            headers = (('content-type', 'application/octet-stream'), ('content-length', '10'))
            body = b''
            _stream_factory = None
            _file_range = None
            _range_stream = stream

        adapter = MultiTenantAsgiAdapter(_DummyRuntime())  # type: ignore[arg-type]
        adapter._dispatch_request = lambda req, allow_streaming: _MockResp()  # type: ignore[method-assign]
        sent_bodies: list[bytes] = []
        recv_count = 0

        async def _recv():
            nonlocal recv_count
            recv_count += 1
            if recv_count == 1:
                await asyncio.sleep(0.05)
                return {'type': 'http.disconnect'}
            await asyncio.sleep(10)
            return {'type': 'http.disconnect'}

        async def _send(msg):
            if msg['type'] == 'http.response.body':
                sent_bodies.append(msg['body'])

        asyncio.run(adapter({'type': 'http', 'method': 'GET', 'path': '/x', 'headers': []}, _recv, _send))
        self.assertTrue(closed_ev.is_set())
        self.assertEqual(sent_bodies, [])

    def test_security_and_protocol_regressions_scanner_search_csv_cloudfs_and_worker(self) -> None:
        # P0-04: >1024-byte PEM BEGIN line, lowercase AKIA, and spaced TargetMode="External"
        long_pem = b'-----BEGIN ' + (b'CUSTOM-' * 200) + b'PRIVATE KEY-----\n'
        sc_p = StreamingContentScanner('text', subject='s-pem')
        for i in range(0, len(long_pem), 17):
            sc_p.feed(long_pem[i:i + 17])
        self.assertEqual(sc_p.finalize()[0], 'failed')

        sc_ak = StreamingContentScanner('text', subject='s-ak')
        sc_ak.feed(b'key=akia')
        sc_ak.feed(b'iosfodnn7example')
        self.assertEqual(sc_ak.finalize()[0], 'failed')

        sc_tm = StreamingContentScanner('text', subject='s-tm')
        sc_tm.feed(b'TargetMode' + (b' ' * 5000) + b'=' + (b' ' * 5000) + b'"External')
        self.assertEqual(sc_tm.finalize()[0], 'failed')

        # P1-18: Cross-budget literal search match is preserved
        hay = (b'x' * 4095) + b'abc' + (b'y' * 100)
        s1 = search_stream_literal(lambda s, e: iter([hay[s:e + 1]]), len(hay), query='abc', start_offset=0, scan_budget_bytes=4096)
        s2 = search_stream_literal(lambda s, e: iter([hay[s:e + 1]]), len(hay), query='abc', start_offset=s1['next_offset'], scan_budget_bytes=4096)
        self.assertEqual([m['byte_offset'] for m in (s1['matches'] + s2['matches'])], [4095])

        # P1-19: CR-only CSV delimiter, field overflow sets truncated=True, exactness check
        cr_csv = b'a,b\r1,2\r3,4'
        r_cr = read_delimited_window_streaming(lambda s, e: iter([cr_csv[s:e + 1]]), len(cr_csv), delimiter=',')
        self.assertEqual(len(r_cr['rows']), 2)
        self.assertTrue(r_cr['total_rows_exact'])

        big_field = b'a\n"' + (b'z' * 140_000) + b'"\n'
        r_bf = read_delimited_window_streaming(lambda s, e: iter([big_field[s:e + 1]]), len(big_field), delimiter=',')
        self.assertTrue(r_bf['truncated'])
        self.assertFalse(r_bf['total_rows_exact'])

        # P2-01: Single multibyte UTF-8 char with limit=1 strictly advances (clamped to >=4)
        zh_raw = '中'.encode('utf-8')
        w_zh = align_utf8_window_slice(lambda s, e: zh_raw[s:e + 1], len(zh_raw), offset=0, limit=1)
        self.assertEqual(w_zh['text'], '中')
        self.assertEqual(w_zh['next_offset'], len(zh_raw))
        self.assertTrue(w_zh['eof'])

        # P0-03 & P1-01: CloudFS streaming EOF verify + full-SHA version token parity
        from veronica.adapters.storage_backends import CloudFsAdapter
        from veronica.adapters import storage_backends as _sb
        from veronica.adapters.storage_connection_store import StorageConnectionSpec
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / 'docs').mkdir()
            f = base / 'docs' / 'doc.bin'
            content = os.urandom(200 * 1024)
            f.write_bytes(content)
            orig_cap = _sb.HARD_MAX_INLINE_BYTES
            try:
                _sb.HARD_MAX_INLINE_BYTES = 64 * 1024
                cfs = CloudFsAdapter(mount_roots={('t1', 'mnt1'): base})
                conn = StorageConnectionSpec(
                    connection_id='c1', tenant_id='t1', display_name='local',
                    backend_kind='cloud_fs', provider='local_posix', state='active',
                    mount_root_id='mnt1', allowed_subpaths=('docs/',),
                    allowed_operations=('read', 'write', 'overwrite'),
                )
                snap = cfs.read_snapshot(conn, PreviewSource(kind='cloud_fs', tenant_id='t1', connection_id='c1', relative_path='docs/doc.bin'), max_bytes=10 * 1024 * 1024)
                self.assertIsNotNone(snap.stream_handle)
                collected = b''.join(snap.stream_handle.open_stream())
                snap.stream_handle.verify_after_eof()
                snap.stream_handle.close()
                self.assertEqual(collected, content)
                self.assertTrue(snap.version_token.startswith('fs-pending:'))
            finally:
                _sb.HARD_MAX_INLINE_BYTES = orig_cap

        # P0-06 & P0-08: Worker scope purge endpoint + duplicate header rejection
        secret = 'worker-reg-secret-0123456789abcdef'
        srv = create_preview_worker_server(host='127.0.0.1', port=0, shared_secret=secret, worker=IsolatedLocalConversionWorker(force_minimal=True))
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            cli = RemotePreviewWorkerClient(base_url=f'http://127.0.0.1:{port}', shared_secret=secret)
            self.assertTrue(cli.purge_scope(tenant_id='t1', scope_id='session:s1'))
            # Duplicate X-Veronica-Tenant-Id rejected with 400
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
            c.putrequest('POST', '/internal/v1/probe')
            c.putheader('Content-Length', '0')
            c.putheader('X-Veronica-Tenant-Id', 't1')
            c.putheader('X-Veronica-Tenant-Id', 'evil')
            c.endheaders()
            r = c.getresponse()
            r.read()
            c.close()
            self.assertEqual(r.status, 400)
        finally:
            srv.shutdown()
            srv.server_close()

        # P1-07: Derived page self-heals when invalidated=1 row is re-published
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            keys = SessionGenerationKeyStore(root / 'keys.sqlite')
            store = EncryptedChunkedDerivedStore(root / 'derived', keys)
            try:
                gen = keys.current_generation('t1', 'session:s1')
                png = _make_valid_png(4, 4)
                self.assertTrue(store.put_derived_page(
                    cache_key='ck', page_num=1, variant='full', tenant_id='t1', scope_id='session:s1',
                    generation=gen, source_key='sk', source_version_token='v1', source_seq=1,
                    render_profile='dpi=144', mime_type='image/png', data=png, width=4, height=4,
                ))
                store.invalidate_scope_source(tenant_id='t1', scope_id='session:s1', source_key='sk')
                self.assertIsNone(store.get_derived_page(cache_key='ck', page_num=1, variant='full', tenant_id='t1', scope_id='session:s1', generation=gen))
                self.assertTrue(store.put_derived_page(
                    cache_key='ck', page_num=1, variant='full', tenant_id='t1', scope_id='session:s1',
                    generation=gen, source_key='sk', source_version_token='v2', source_seq=2,
                    render_profile='dpi=144', mime_type='image/png', data=png, width=4, height=4,
                ))
                self.assertEqual(store.get_derived_page(cache_key='ck', page_num=1, variant='full', tenant_id='t1', scope_id='session:s1', generation=gen)['data'], png)
            finally:
                store.close()
                keys.close()

    def test_csv_encrypted_checkpoint_deep_paging_crlf_split_and_erasure(self) -> None:
        # 1. CRLF split across chunk boundaries: checkpoint must never land on '\n' or create phantom blank rows
        crlf_rows = ['id,label,val'] + [f'{i},row-{i},{i * 10}' for i in range(2500)]
        crlf_bytes = ('\r\n'.join(crlf_rows) + '\r\n').encode('utf-8')
        # Record 0=header, Record 999=data row 998 ('998,row-998,9980\r\n'); its end records checkpoint 1000
        # pointing to Record 1000=data row 999 ('999,row-999,9990\r\n'). Split directly between '\r' and '\n'.
        rec999_cr = crlf_bytes.find(b'998,row-998,9980\r\n') + len(b'998,row-998,9980')
        self.assertEqual(crlf_bytes[rec999_cr:rec999_cr + 2], b'\r\n')

        def _split_cr_lf_iter(s: int, e: int):
            pos = s
            while pos <= e:
                if pos <= rec999_cr <= e:
                    # Cut right AFTER '\r' so '\n' starts the next chunk
                    cut = rec999_cr + 1
                    yield crlf_bytes[pos:cut]
                    pos = cut
                    continue
                nxt = min(e + 1, pos + 4096)
                yield crlf_bytes[pos:nxt]
                pos = nxt

        p0 = read_delimited_window_streaming(_split_cr_lf_iter, len(crlf_bytes), delimiter=',', offset=1005, limit=5)
        cps = {cp['record_number']: cp['next_record_byte_offset'] for cp in p0['checkpoints']}
        self.assertIn(1000, cps)
        cp1000_off = cps[1000]
        # Next byte at checkpoint MUST be start of row 999 (data index 999 = record 1000), NEVER '\n'
        self.assertTrue(crlf_bytes[cp1000_off:].startswith(b'999,row-999,9990\r\n'))
        p_resume = read_delimited_window_streaming(
            _split_cr_lf_iter, len(crlf_bytes), delimiter=',', offset=999, limit=5,
            checkpoint_offset=cp1000_off, checkpoint_record=1000, headers_hint=p0['headers'],
        )
        self.assertEqual([r[0]['value'] for r in p_resume['rows']], [999, 1000, 1001, 1002, 1003])

        # 2. > 19 MiB deep CSV jump across 16 MiB single-scan barrier + checkpoint reuse + mid-file jump after high checkpoint
        pad = 'x' * 78
        row_count = 220_000
        csv_lines = ['id,tag,payload\r\n'] + [f'{i},t-{i % 97},{pad}\r\n' for i in range(row_count)]
        big_csv = ''.join(csv_lines).encode('utf-8')
        self.assertGreater(len(big_csv), 19 * 1024 * 1024)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cur_csv = {'bytes': big_csv, 'ver': 'sbx:csv-v1'}

            def _sandbox_resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int):
                data = cur_csv['bytes']
                def _open():
                    for i in range(0, len(data), 512 * 1024):
                        yield data[i:i + 512 * 1024]
                return SourceSnapshot(
                    source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                    filename='metrics.csv',
                    declared_mime='text/csv',
                    byte_length=len(data),
                    version_token=cur_csv['ver'],
                    sha256='',
                    stream_handle=StreamedSourceHandle(
                        total_bytes=len(data),
                        header_bytes=data[:4096],
                        stream_factory=_open,
                    ),
                    supports_in_place_write=True,
                )

            svc = PreviewService(root, sandbox_resolver=_sandbox_resolver, action_authorizer=lambda **_: True)
            share_svc = PreviewShareService(svc)
            try:
                svc.put_preview_policy(
                    tenant_id='t1',
                    principal_id='alice',
                    payload={
                        'expected_version': 0,
                        'policy': {
                            'max_file_bytes': 64 * 1024 * 1024,
                            'max_share_total_bytes': 64 * 1024 * 1024,
                            'allow_external_share': True,
                            'allow_public_link_share': True,
                        },
                    },
                )
                desc = svc.resolve_preview(
                    tenant_id='t1',
                    principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/metrics.csv'},
                )
                d_id = desc['descriptor_id']

                # Deep jump past 16 MiB barrier (row 210,000 lives around byte ~18.5 MiB)
                deep = svc.get_sheet_resource(tenant_id='t1', principal_id='alice', descriptor_id=d_id, sheet_index=0, offset=210_000, limit=5)
                self.assertNotIn('checkpoints', deep)
                self.assertEqual(deep['headers'], ['id', 'tag', 'payload'])
                self.assertEqual([r[0]['value'] for r in deep['rows']], [210_000, 210_001, 210_002, 210_003, 210_004])
                self.assertTrue(deep['has_more'])

                # Second request at offset 210_050 hits persisted encrypted checkpoint (scanned_bytes << 1 MiB)
                fast_hit = svc.get_sheet_resource(tenant_id='t1', principal_id='alice', descriptor_id=d_id, sheet_index=0, offset=210_050, limit=3)
                self.assertEqual([r[0]['value'] for r in fast_hit['rows']], [210_050, 210_051, 210_052])
                self.assertLess(fast_hit['scanned_bytes'], 1024 * 1024)

                # Intermediate jump (row 150,000) when higher checkpoint (210,000) already exists still succeeds cleanly
                mid = svc.get_sheet_resource(tenant_id='t1', principal_id='alice', descriptor_id=d_id, sheet_index=0, offset=150_000, limit=3)
                self.assertEqual([r[0]['value'] for r in mid['rows']], [150_000, 150_001, 150_002])

                # Confirm checkpoint row is persisted encrypted in derived_cache (not plaintext headers in DB)
                cp_rows = svc.derived._conn.execute(
                    "SELECT payload_sealed FROM derived_cache WHERE tenant_id = 't1' AND scope_id = 'session:s1' AND invalidated = 0"
                ).fetchall()
                self.assertGreaterEqual(len(cp_rows), 1)
                self.assertNotIn(b'metrics', bytes(cp_rows[0]['payload_sealed']))
                self.assertNotIn(b'checkpoints', bytes(cp_rows[0]['payload_sealed']))

                # Shared CSV deep checkpoint paging + physical purge on revocation
                created = share_svc.create_share(
                    tenant_id='t1',
                    principal_id='alice',
                    payload={
                        'session_id': 's1',
                        'title': 'Deep CSV Share',
                        'visibility': 'public_link',
                        'expires_in_seconds': 3600,
                        'items': [{'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/metrics.csv'}],
                    },
                )
                tok = created['share_token']
                item_id = share_svc.get_public_share_view(token=tok)['items'][0]['item_id']
                sh_deep = share_svc.get_shared_item_sheet(token=tok, item_id=item_id, sheet_index=0, offset=210_000, limit=3)
                self.assertNotIn('checkpoints', sh_deep)
                self.assertEqual([r[0]['value'] for r in sh_deep['rows']], [210_000, 210_001, 210_002])

                # Revoking share physically purges share's encrypted checkpoint cache
                share_scope = f"share:{created['share_id']}"
                self.assertGreaterEqual(
                    svc.derived._conn.execute(
                        "SELECT COUNT(*) FROM derived_cache WHERE tenant_id = 't1' AND scope_id = ?",
                        (share_scope,),
                    ).fetchone()[0],
                    1,
                )
                share_svc.revoke_share(tenant_id='t1', actor_principal_id='alice', share_id=created['share_id'], reason='done')
                self.assertEqual(
                    svc.derived._conn.execute(
                        "SELECT COUNT(*) FROM derived_cache WHERE tenant_id = 't1' AND scope_id = ?",
                        (share_scope,),
                    ).fetchone()[0],
                    0,
                )

                # Erasing session physically purges tenant's encrypted checkpoint cache
                svc.erase_session_previews(tenant_id='t1', session_id='s1', actor_principal_id='alice')
                self.assertEqual(
                    svc.derived._conn.execute(
                        "SELECT COUNT(*) FROM derived_cache WHERE tenant_id = 't1' AND scope_id = 'session:s1'",
                    ).fetchone()[0],
                    0,
                )
            finally:
                svc.close()

    def test_recheck_regressions_targetmode_streamed_docx_stage_fence_seq_edit_and_csv_eof(self) -> None:
        import io as _io
        from zipfile import ZipFile

        # 1. P0-04: Chunk-split TargetMode followed by >16 KiB whitespace + consecutive TargetMode
        sc1 = StreamingContentScanner('text', subject='tm-split')
        sc1.feed(b'<Relationship Id="r1" Target')
        sc1.feed(b'Mode' + (b' ' * 20_000) + b'=' + (b' ' * 20_000) + b'"External"/>')
        self.assertEqual(sc1.finalize()[0], 'failed')

        sc2 = StreamingContentScanner('text', subject='tm-dup')
        sc2.feed(b'TargetMode TargetMode="External"')
        self.assertEqual(sc2.finalize()[0], 'failed')

        # Adversarial non-matching TargetModeX / TargetModeT must terminate immediately (no infinite loop!)
        sc3 = StreamingContentScanner('text', subject='tm-benign')
        sc3.feed(b'TargetModeX TargetModeT TargetMode=Internal TargetMode="Internal"')
        self.assertEqual(sc3.finalize()[0], 'passed')

        sc4 = StreamingContentScanner('text', subject='tm-adj')
        sc4.feed(b'TargetModeTargetMode="External"')
        self.assertEqual(sc4.finalize()[0], 'failed')

        # 2. P1-19B: CSV trailing empty quoted record at EOF without newline (`h\n1\n""`)
        eof_csv = b'h\n1\n""'
        r_eof = read_delimited_window_streaming(lambda s, e: iter([eof_csv[s:e + 1]]), len(eof_csv), delimiter=',')
        self.assertEqual(len(r_eof['rows']), 2)
        self.assertEqual(r_eof['rows'][0][0]['value'], 1)
        self.assertIsNone(r_eof['rows'][1][0]['value'])
        self.assertEqual(r_eof['total_rows'], 2)
        self.assertTrue(r_eof['total_rows_exact'])
        self.assertFalse(r_eof['has_more'])
        self.assertEqual(r_eof['next_offset'], 2)

        # 3. P0-06: WorkerStageStore generation + upload-start purge fence & in_use_pending reporting
        st = WorkerStageStore(max_total_bytes=1024 * 1024, ttl_seconds=60.0)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                f_in = Path(tmp) / 'inflight.pdf'
                f_in.write_bytes(b'%PDF-1.4\n%%EOF\n')
                started_before_purge = time.monotonic()
                time.sleep(0.01)
                removed, pending = st.purge_scope(tenant_id='t1', scope_hash='sc1', erased_generation=2)
                self.assertEqual((removed, pending), (0, 0))
                # Upload started before purge is rejected and temp file is unlinked
                with self.assertRaises(PermissionError):
                    st.put_file(
                        tenant_id='t1', scope_hash='sc1', input_sha256='a' * 64,
                        src_path=f_in, size=15, session_generation=3, upload_started_mono=started_before_purge,
                    )
                self.assertFalse(f_in.exists())
                # Stale generation <= erased_generation is rejected even if started after purge
                f_gen = Path(tmp) / 'oldgen.pdf'
                f_gen.write_bytes(b'%PDF-1.4\n%%EOF\n')
                with self.assertRaises(PermissionError):
                    st.put_file(
                        tenant_id='t1', scope_hash='sc1', input_sha256='a' * 64,
                        src_path=f_gen, size=15, session_generation=2, upload_started_mono=time.monotonic(),
                    )
                self.assertFalse(f_gen.exists())
                # Active pinned entry reports in_use_pending=1 until released
                f_ok = Path(tmp) / 'gen3.pdf'
                f_ok.write_bytes(b'%PDF-1.4\n%%EOF\n')
                m_ok = st.put_file(
                    tenant_id='t1', scope_hash='sc1', input_sha256='b' * 64,
                    src_path=f_ok, size=15, session_generation=3, upload_started_mono=time.monotonic(),
                )
                pinned = st.acquire_path(stage_id=m_ok['stage_id'], tenant_id='t1', scope_hash='sc1', input_sha256='b' * 64)
                self.assertIsNotNone(pinned)
                rem2, pend2 = st.purge_scope(tenant_id='t1', scope_hash='sc1', erased_generation=3)
                self.assertEqual((rem2, pend2), (1, 1))
                st.release_path(m_ok['stage_id'])
                rem3, pend3 = st.purge_scope(tenant_id='t1', scope_hash='sc1', erased_generation=3)
                self.assertEqual((rem3, pend3), (0, 0))
                # Unlink I/O failure MUST keep entry in index so retry does not falsely return (0, 0)
                f_err = Path(tmp) / 'ioerr.pdf'
                f_err.write_bytes(b'%PDF-1.4\n%%EOF\n')
                m_err = st.put_file(
                    tenant_id='t1', scope_hash='sc_io', input_sha256='c' * 64,
                    src_path=f_err, size=15, session_generation=1, upload_started_mono=time.monotonic(),
                )
                orig_unlink = Path.unlink
                def _fail_once(p_self, *a, **kw):
                    if p_self.name == m_err['stage_id']:
                        raise PermissionError('simulated-ebusy')
                    return orig_unlink(p_self, *a, **kw)
                Path.unlink = _fail_once  # type: ignore[method-assign]
                try:
                    with self.assertRaises(OSError):
                        st.purge_scope(tenant_id='t1', scope_hash='sc_io', erased_generation=1)
                finally:
                    Path.unlink = orig_unlink  # type: ignore[method-assign]
                # Entry is STILL present after failed unlink; retry succeeds and actually removes it
                rem_retry, pend_retry = st.purge_scope(tenant_id='t1', scope_hash='sc_io', erased_generation=1)
                self.assertEqual((rem_retry, pend_retry), (1, 0))
                # Pinned entry whose unlink fails BOTH during purge AND during release_path stays indexed for retry
                f_pin_err = Path(tmp) / 'pin_ioerr.pdf'
                f_pin_err.write_bytes(b'%PDF-1.4\n%%EOF\n')
                m_pin_err = st.put_file(
                    tenant_id='t1', scope_hash='sc_pin_io', input_sha256='d' * 64,
                    src_path=f_pin_err, size=15, session_generation=1, upload_started_mono=time.monotonic(),
                )
                self.assertIsNotNone(st.acquire_path(stage_id=m_pin_err['stage_id'], tenant_id='t1', scope_hash='sc_pin_io', input_sha256='d' * 64))
                fail_left = {'n': 2}
                def _fail_twice(p_self, *a, **kw):
                    if p_self.name == m_pin_err['stage_id'] and fail_left['n'] > 0:
                        fail_left['n'] -= 1
                        raise PermissionError('simulated-ebusy-pinned')
                    return orig_unlink(p_self, *a, **kw)
                Path.unlink = _fail_twice  # type: ignore[method-assign]
                try:
                    with self.assertRaises(OSError):
                        st.purge_scope(tenant_id='t1', scope_hash='sc_pin_io', erased_generation=1)
                    st.release_path(m_pin_err['stage_id'])
                finally:
                    Path.unlink = orig_unlink  # type: ignore[method-assign]
                self.assertEqual(st.purge_scope(tenant_id='t1', scope_hash='sc_pin_io', erased_generation=1), (1, 0))
        finally:
            st.close()

        # 4. P0-05, P1-09, P1-05, P1-17: Streamed DOCX ZIP check, stable source_versions.seq, 3 MiB API edit + 1.5 MiB inline edit
        def _build_docx(*, malicious: bool = False) -> bytes:
            buf = _io.BytesIO()
            with ZipFile(buf, 'w') as zf:
                zf.writestr('[Content_Types].xml', '<Types><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
                body = '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><w:document/>' if malicious else '<w:document><w:body><w:p><w:r><w:t>Hello Streamed DOCX</w:t></w:r></w:p></w:body></w:document>'
                zf.writestr('word/document.xml', body)
            return buf.getvalue()

        good_docx = _build_docx(malicious=False)
        bad_docx = _build_docx(malicious=True)
        txt_3m = (b'veronica-3mib-editable-line\n' * 110_000)  # ~3.08 MiB (> 2 MiB inline, <= 4 MiB API edit)
        txt_1m = (b'veronica-1mib-inline-line\n' * 45_000)     # ~1.17 MiB (<= 2 MiB inline)
        self.assertGreater(len(txt_3m), 2 * 1024 * 1024)
        self.assertLess(len(txt_3m), 4 * 1024 * 1024)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            blobs = {
                '/mnt/user-data/workspace/good.docx': (good_docx, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'sbxfs:1:1:1:1:1'),
                '/mnt/user-data/workspace/bad.docx': (bad_docx, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'sbxfs:2:2:2:2:2'),
                '/mnt/user-data/workspace/api3m.txt': (txt_3m, 'text/plain', 'sbxfs:3:3:3:3:3'),
                '/mnt/user-data/workspace/inline1m.txt': (txt_1m, 'text/plain', 'sbxfs:4:4:4:4:4'),
            }

            def _sbx_res(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int):
                raw, mime, vt = blobs[path]
                def _open():
                    for i in range(0, len(raw), 128 * 1024):
                        yield raw[i:i + 128 * 1024]
                return SourceSnapshot(
                    source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                    filename=Path(path).name,
                    declared_mime=mime,
                    byte_length=len(raw),
                    version_token=vt,
                    sha256='',
                    stream_handle=StreamedSourceHandle(total_bytes=len(raw), header_bytes=raw[:4096], stream_factory=_open),
                    supports_in_place_write=True,
                )

            written_edits: dict[str, bytes] = {}
            def _sbx_writer(*, tenant_id: str, principal_id: str, session_id: str, path: str, data: bytes, expected_version_token: str | None = None, **kwargs):
                written_edits[path] = data
                new_vt = f'sbx:{hashlib.sha256(data).hexdigest()[:32]}:{len(data)}'
                blobs[path] = (data, 'text/plain', new_vt)
                return {'version_token': new_vt, 'byte_length': len(data)}

            svc = PreviewService(root, sandbox_resolver=_sbx_res, sandbox_writer=_sbx_writer, action_authorizer=lambda **_: True)
            try:
                # Raise tenant policy max_edit_bytes to 4 MiB (HARD_MAX_EDIT_BYTES) to verify full 4 MiB API edit ceiling
                svc.put_preview_policy(
                    tenant_id='t1',
                    principal_id='alice',
                    payload={'expected_version': 0, 'policy': {'max_edit_bytes': 4 * 1024 * 1024}},
                )
                # P0-05: Streamed good DOCX resolves cleanly without NameError; malicious DOCX fails closed
                d_docx = svc.resolve_preview(
                    tenant_id='t1', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/good.docx'},
                )
                self.assertEqual(d_docx['representation']['format'], 'docx')
                with self.assertRaises(PreviewForbiddenError):
                    svc.resolve_preview(
                        tenant_id='t1', principal_id='alice',
                        source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/bad.docx'},
                    )
                # Failed scan must NOT create a source_versions row
                bad_sv = svc._db.execute(
                    "SELECT seq FROM source_versions WHERE source_key LIKE '%bad.docx'"
                ).fetchone()
                self.assertIsNone(bad_sv)

                # P1-09: Re-resolving unchanged streamed file preserves source_versions.seq
                d1 = svc.resolve_preview(
                    tenant_id='t1', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/api3m.txt'},
                )
                seq1 = int(svc._db.execute("SELECT seq FROM source_versions WHERE source_key LIKE '%api3m.txt'").fetchone()['seq'])
                d2 = svc.resolve_preview(
                    tenant_id='t1', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/api3m.txt'},
                )
                seq2 = int(svc._db.execute("SELECT seq FROM source_versions WHERE source_key LIKE '%api3m.txt'").fetchone()['seq'])
                self.assertEqual(seq1, seq2)

                # P1-17: 3 MiB complete streamed text exposes API edit-source AND completes full apply_edit round-trip
                self.assertTrue(d1['representation']['truncated'])
                self.assertEqual(d1['edit_capability']['edit_mode'], 'direct_text')
                self.assertIsNotNone(d1['edit_source_url'])
                edit_bytes, _, _ = svc.get_edit_source(tenant_id='t1', principal_id='alice', descriptor_id=d1['descriptor_id'])
                self.assertEqual(edit_bytes, txt_3m)
                edited_text = edit_bytes.decode('utf-8') + 'appended-via-api\n'
                edit_receipt = svc.apply_edit(
                    tenant_id='t1',
                    principal_id='alice',
                    descriptor_id=d1['descriptor_id'],
                    header_idempotency='idem-3m-edit',
                    payload={
                        'save_mode': 'in_place_overwrite',
                        'expected_version_token': d1['representation']['version_token'],
                        'content_utf8': edited_text,
                    },
                )
                self.assertTrue(edit_receipt['ok'])
                self.assertTrue(bool(edit_receipt.get('new_version_token')))
                self.assertEqual(written_edits['/mnt/user-data/workspace/api3m.txt'], edited_text.encode('utf-8'))

                # P1-17: 1.17 MiB streamed text gets full inline_text (rep.truncated=False) for browser inline editing
                d_1m = svc.resolve_preview(
                    tenant_id='t1', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/inline1m.txt'},
                )
                self.assertFalse(d_1m['representation']['truncated'])
                self.assertEqual(d_1m['edit_capability']['edit_mode'], 'direct_text')
                self.assertEqual(len(d_1m['inline_text'].encode('utf-8')), len(txt_1m))

                # P1-05: _invalidate_source_state advances source_versions BEFORE invalidating caches so stale writer fails
                src_key_3m = svc._db.execute("SELECT source_key FROM source_versions WHERE source_key LIKE '%api3m.txt'").fetchone()['source_key']
                gen_s1 = svc.keys.current_generation('t1', 'session:s1')
                svc._invalidate_source_state('t1', 'session:s1', src_key_3m, new_version_token='sbx:edited-v2')
                self.assertFalse(
                    svc._is_source_version_current('t1', 'session:s1', src_key_3m, d1['representation']['version_token'], gen_s1, expected_seq=seq1)
                )
            finally:
                svc.close()

        # 5. P2-04: Real legacy SQLite migration reads & decrypts pre-migration object + writes new segmented object
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            keys = SessionGenerationKeyStore(root / 'keys.sqlite')
            gen = keys.current_generation('t1', 'session:legacy')
            legacy_payload = b'Legacy pre-upgrade encrypted chunk content!' * 100
            obj_id = 'chk_legacy_real'
            chunk_sha = hashlib.sha256(legacy_payload).hexdigest()
            scope_tag = hashlib.sha256(f't1\0session:legacy\0{gen}'.encode('utf-8')).hexdigest()[:32]
            obj_dir = root / 'derived' / 'chunks' / scope_tag / obj_id
            obj_dir.mkdir(parents=True)
            chunk_aad = f'chunk|t1|session:legacy|{gen}|{obj_id}|0|{len(legacy_payload)}|{chunk_sha}'.encode('utf-8')
            (obj_dir / 'chunk_000000.enc').write_bytes(keys.seal('t1', 'session:legacy', gen, aad=chunk_aad, plaintext=legacy_payload))
            manifest_doc = {
                'total_bytes': len(legacy_payload),
                'chunk_size': 262144,
                'chunks': [{'index': 0, 'offset': 0, 'length': len(legacy_payload), 'sha256': chunk_sha}],
            }
            manifest_aad = f'manifest|t1|session:legacy|{gen}|{obj_id}'.encode('utf-8')
            manifest_sealed = keys.seal('t1', 'session:legacy', gen, aad=manifest_aad, plaintext=json.dumps(manifest_doc).encode('utf-8'))

            db_path = root / 'derived' / 'derived_index.sqlite'
            conn = sqlite3.connect(str(db_path))
            conn.execute(
                'CREATE TABLE chunked_objects (object_id TEXT PRIMARY KEY, tenant_id TEXT, scope_id TEXT, generation INTEGER, source_key TEXT, total_bytes INTEGER, total_sha256 TEXT, chunk_size INTEGER, manifest_sealed BLOB, metadata_json TEXT, invalidated INTEGER DEFAULT 0, created_at REAL)'
            )
            conn.execute(
                'CREATE TABLE preview_jobs (job_id TEXT PRIMARY KEY, descriptor_id TEXT, tenant_id TEXT, scope_id TEXT, source_key TEXT, state TEXT, attempt INTEGER, converter_id TEXT, source_version_token TEXT, policy_version INTEGER, session_generation INTEGER, error_code TEXT, created_at REAL, updated_at REAL, capability_mode TEXT)'
            )
            conn.execute(
                'INSERT INTO chunked_objects VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1.0)',
                (obj_id, 't1', 'session:legacy', gen, 'sk:legacy', len(legacy_payload), chunk_sha, 262144, manifest_sealed, '{}'),
            )
            conn.commit()
            conn.close()

            store = EncryptedChunkedDerivedStore(root / 'derived', keys)
            try:
                decrypted = b''.join(
                    store.read_verified_range(
                        tenant_id='t1', scope_id='session:legacy', generation=gen,
                        object_id=obj_id, start=0, end=len(legacy_payload) - 1,
                    )
                )
                self.assertEqual(decrypted, legacy_payload)
                # Post-migration segmented write + read also succeeds cleanly
                new_payload = os.urandom(8192)
                info_new = store.put_chunked_stream(
                    tenant_id='t1', scope_id='session:legacy', generation=gen,
                    object_key='sk:new', chunks=iter([new_payload]),
                    max_bytes=1024 * 1024, metadata={'format': 'binary'},
                )
                got_new = b''.join(
                    store.read_verified_range(
                        tenant_id='t1', scope_id='session:legacy', generation=gen,
                        object_id=info_new['object_id'], start=0, end=len(new_payload) - 1,
                    )
                )
                self.assertEqual(got_new, new_payload)
            finally:
                store.close()
                keys.close()


if __name__ == '__main__':
    unittest.main()
