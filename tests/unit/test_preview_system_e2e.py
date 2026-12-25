"""End-to-end verification suite for Dedicated Preview Service & Unified Multi-Format Preview/Edit.

Covers:
  1. Pure contract validation (positive & negative fail-closed fixtures).
  2. Authorization & tenant/principal/session isolation matrix (cross-tenant, cross-principal,
     opaque ETag anti-probing, guessed IDs, revoked auth, tenant suspension, Sig v2 tampering).
  3. Online edit, CAS (428 / 409 / 412), idempotency retry, immutable delivery protection,
     BP03R3 pre-write scan, post-save invalidation (cache + descriptor + active stream lease),
     and save-ok-but-preview-unavailable degradation.
  4. RFC 9110 Range streaming (200/206/416, HEAD, If-Match 412, If-Range strong-only) across
     BOTH native HTTP server and ASGI 3.0 adapter, plus mid-stream chunk tamper & revocation.
  5. BP03R2 cryptographic erasure, retryable cleanup obligations (`cleanup_pending` -> `verified_erased`),
     and restart/backup disposition replay.
  6. Security fixtures: SSRF / IMDS / DNS rebinding / 3xx redirect, Cloud FS symlink escape,
     ZIP bomb / macro / XXE / encrypted ZIP / disguised ELF / playlist video, and process-group kill.
  7. Full format matrix (code, text, markdown, html, svg, json, yaml, csv, tsv, png, pdf,
     wav, mp4, docx, pptx, xlsx, odt, odp, ods, binary) + Boundary-3 Sig v2 worker server.
  8. Tenant default + app override policy CAS & inheritance tombstone + storage connection lifecycle.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time
import unittest
from urllib import error as urlerror
from urllib import request as urlrequest
from zipfile import ZipFile, ZIP_DEFLATED
import zlib

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry, SandboxEgressError
from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
from veronica.adapters.storage_backends import CloudFsAdapter, ObjectStorageAdapter
from veronica.multi_process_topology import InterserviceAuthVerifier
from veronica.preview_contract import (
    PreviewContractError,
    PreviewSource,
    Representation,
    TenantPreviewPolicy,
)
from veronica.preview_formats import detect_real_format
from veronica.preview_service import (
    PreviewForbiddenError,
    PreviewMethodNotAllowedError,
    PreviewPreconditionFailedError,
    PreviewPreconditionRequiredError,
    PreviewService,
)
from veronica.preview_worker_service import (
    RemotePreviewWorkerClient,
    create_preview_worker_server,
    run_isolated_command,
    sign_worker_dispatch_headers,
)
from veronica.http_server import _VeronicaThreadingHTTPServer
from veronica.tenant_runtime import MultiTenantPlatformRuntime, _make_multitenant_handler


# ── Binary Fixture Builders (Minimal Valid Samples, Zero External Deps) ──────

def _make_png(width: int = 2, height: int = 2) -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack('>I', len(payload)) + tag + payload + struct.pack('>I', crc)

    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    raw_rows = b''.join(b'\x00' + b'\x40\x80\xc0' * width for _ in range(height))
    idat = zlib.compress(raw_rows)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', idat) + chunk(b'IEND', b'')


def _make_wav(duration_ms: int = 50) -> bytes:
    sample_rate = 8000
    num_samples = int(sample_rate * duration_ms / 1000)
    pcm = b'\x80' * num_samples
    header = struct.pack(
        '<4sI4s4sIHHIIHH4sI',
        b'RIFF', 36 + len(pcm), b'WAVE',
        b'fmt ', 16, 1, 1, sample_rate, sample_rate, 1, 8,
        b'data', len(pcm),
    )
    return header + pcm


def _make_mp4_stub() -> bytes:
    return struct.pack('>I4s4sI4s', 20, b'ftyp', b'isom', 512, b'isom') + b'\x00\x00\x00\x08free'


def _make_pdf(pages: int = 1, extra: bytes = b'') -> bytes:
    body = b'%PDF-1.4\n'
    for i in range(pages):
        body += f'{i + 1} 0 obj\n<< /Type /Page >>\nendobj\n'.encode('ascii')
    return body + extra + b'%%EOF\n'


def _make_zip(entries: dict[str, bytes], *, compress_type: int = ZIP_DEFLATED) -> bytes:
    buf = io.BytesIO()
    with ZipFile(buf, 'w', compression=compress_type) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return buf.getvalue()


def _make_docx() -> bytes:
    return _make_zip({
        '[Content_Types].xml': b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
        'word/document.xml': (
            b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            b'<w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Architecture Overview</w:t></w:r></w:p>'
            b'<w:p><w:r><w:t>Hello Veronica DOCX</w:t></w:r></w:p></w:body></w:document>'
        ),
    })


def _make_pptx() -> bytes:
    return _make_zip({
        'ppt/presentation.xml': (
            b'<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            b'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            b'<p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst></p:presentation>'
        ),
        'ppt/_rels/presentation.xml.rels': (
            b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            b'<Relationship Id="rId1" Type="slide" Target="slides/slide1.xml"/></Relationships>'
        ),
        'ppt/slides/slide1.xml': (
            b'<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            b'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            b'<a:p><a:r><a:t>Slide One Title</a:t></a:r></a:p></p:sld>'
        ),
    })


def _make_xlsx() -> bytes:
    return _make_zip({
        'xl/workbook.xml': (
            b'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            b'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            b'<sheets><sheet name="Sales" sheetId="1" r:id="rId1"/>'
            b'<sheet name="Summary" sheetId="2" r:id="rId2"/></sheets></workbook>'
        ),
        'xl/_rels/workbook.xml.rels': (
            b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            b'<Relationship Id="rId1" Type="ws" Target="worksheets/sheet1.xml"/>'
            b'<Relationship Id="rId2" Type="ws" Target="worksheets/sheet2.xml"/></Relationships>'
        ),
        'xl/sharedStrings.xml': (
            b'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            b'<si><t>Region</t></si><si><t>Revenue</t></si><si><t>APAC</t></si></sst>'
        ),
        'xl/worksheets/sheet1.xml': (
            b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            b'<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
            b'<row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2"><f>SUM(100,50)</f><v>150</v></c></row>'
            b'</sheetData></worksheet>'
        ),
        'xl/worksheets/sheet2.xml': (
            b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            b'<row r="1"><c r="A1" t="inlineStr"><is><t>Total</t></is></c><c r="B1"><v>150</v></c></row>'
            b'</sheetData></worksheet>'
        ),
    })


def _make_odf(kind: str) -> bytes:
    mimes = {
        'odt': b'application/vnd.oasis.opendocument.text',
        'odp': b'application/vnd.oasis.opendocument.presentation',
        'ods': b'application/vnd.oasis.opendocument.spreadsheet',
    }
    if kind == 'ods':
        content = (
            b'<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            b'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
            b'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
            b'<office:body><office:spreadsheet><table:table table:name="Ledger">'
            b'<table:table-row><table:table-cell><text:p>Item</text:p></table:table-cell>'
            b'<table:table-cell><text:p>Amount</text:p></table:table-cell></table:table-row>'
            b'<table:table-row><table:table-cell><text:p>Server</text:p></table:table-cell>'
            b'<table:table-cell office:value-type="float" office:value="42"><text:p>42</text:p></table:table-cell></table:table-row>'
            b'</table:table></office:spreadsheet></office:body></office:document-content>'
        )
    elif kind == 'odp':
        content = (
            b'<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            b'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
            b'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
            b'<office:body><office:presentation><draw:page><text:p>ODP Deck Slide 1</text:p></draw:page>'
            b'</office:presentation></office:body></office:document-content>'
        )
    else:
        content = (
            b'<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            b'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
            b'<office:body><office:text><text:h>ODT Heading</text:h><text:p>Hello ODT</text:p>'
            b'</office:text></office:body></office:document-content>'
        )
    return _make_zip({'mimetype': mimes[kind], 'content.xml': content})


# ── Controlled Local S3-Compatible HTTP Fixture (Real If-Match / If-None-Match) ──

def _start_mock_s3_server() -> Tuple[ThreadingHTTPServer, Dict[Tuple[str, str], Dict[str, Any]], int]:
    store: Dict[Tuple[str, str], Dict[str, Any]] = {}
    lock = threading.Lock()

    class _S3Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            path_only, _, qs = self.path.partition('?')
            if path_only == '/redirect-trap':
                self.send_response(302)
                self.send_header('Location', 'http://169.254.169.254/latest/meta-data/')
                self.end_headers()
                return
            parts = [p for p in path_only.split('/') if p]
            if not parts:
                self.send_response(404)
                self.end_headers()
                return
            bucket = parts[0]
            if len(parts) == 1:
                # ListObjectsV2
                with lock:
                    items = [
                        (k, v) for (b, k), v in store.items() if b == bucket
                    ]
                xml_items = ''.join(
                    f'<Contents><Key>{k}</Key><Size>{len(v["data"])}</Size><ETag>"{v["etag"]}"</ETag></Contents>'
                    for k, v in sorted(items)
                )
                xml = f'<?xml version="1.0" encoding="UTF-8"?><ListBucketResult>{xml_items}</ListBucketResult>'.encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/xml')
                self.send_header('Content-Length', str(len(xml)))
                self.end_headers()
                self.wfile.write(xml)
                return
            key = '/'.join(parts[1:])
            with lock:
                rec = store.get((bucket, key))
            if rec is None:
                self.send_response(404)
                self.end_headers()
                return
            data = rec['data']
            self.send_response(200)
            self.send_header('Content-Type', rec['content_type'])
            self.send_header('ETag', f'"{rec["etag"]}"')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_PUT(self) -> None:
            path_only = self.path.split('?', 1)[0]
            parts = [p for p in path_only.split('/') if p]
            if len(parts) < 2:
                self.send_response(400)
                self.end_headers()
                return
            bucket, key = parts[0], '/'.join(parts[1:])
            length = int(self.headers.get('Content-Length') or '0')
            body = self.rfile.read(length)
            if_match = (self.headers.get('If-Match') or '').strip().strip('"')
            if_none_match = (self.headers.get('If-None-Match') or '').strip()

            with lock:
                existing = store.get((bucket, key))
                if if_none_match == '*' and existing is not None:
                    self.send_response(412)
                    self.end_headers()
                    return
                if if_match:
                    if existing is None or existing['etag'] != if_match:
                        self.send_response(412)
                        self.end_headers()
                        return
                etag = hashlib.md5(body).hexdigest()
                store[(bucket, key)] = {
                    'data': body,
                    'etag': etag,
                    'content_type': self.headers.get('Content-Type') or 'application/octet-stream',
                }
            self.send_response(200)
            self.send_header('ETag', f'"{etag}"')
            self.send_header('Content-Length', '0')
            self.end_headers()

    srv = ThreadingHTTPServer(('127.0.0.1', 0), _S3Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, store, port


class PreviewSystemEndToEndTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix='veronica_preview_e2e_')
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # ── 1. Contract Positive & Negative Fail-Closed Tests ────────────────────

    def test_contract_fail_closed_validation(self) -> None:
        # Unknown schema_version rejected
        with self.assertRaises(PreviewContractError):
            PreviewSource.from_payload({'schema_version': 99, 'kind': 'sandbox_file', 'session_id': 's1', 'path': '/a.txt'})
        # Unknown enum rejected
        with self.assertRaises(PreviewContractError):
            PreviewSource.from_payload({'kind': 'ftp_server', 'path': '/a.txt'})
        # Path traversal rejected
        with self.assertRaises(PreviewContractError):
            PreviewSource.from_payload({'kind': 'cloud_fs', 'tenant_id': 't1', 'connection_id': 'c1', 'relative_path': '../etc/passwd'})
        # Weak ETag rejected
        with self.assertRaises(PreviewContractError):
            Representation.from_payload({
                'representation_id': 'prep_1', 'role': 'source', 'format': 'html', 'mime_type': 'text/html',
                'transport_kind': 'inline', 'isolation_tier': 'static_sandbox_iframe', 'byte_length': 10,
                'version_token': 'v12345678', 'etag': 'W/"weak"', 'content_digest': 'a' * 64,
            })
        # Truncated HTML escalating to isolated_origin_iframe rejected
        with self.assertRaises(PreviewContractError):
            Representation.from_payload({
                'representation_id': 'prep_2', 'role': 'source', 'format': 'html', 'mime_type': 'text/html',
                'transport_kind': 'inline', 'isolation_tier': 'isolated_origin_iframe', 'byte_length': 10,
                'version_token': 'v12345678', 'etag': '"strong123"', 'content_digest': 'a' * 64, 'truncated': True,
            })
        # Enabling edit on readonly format (pdf / docx) rejected
        with self.assertRaises(PreviewContractError):
            TenantPreviewPolicy.from_payload({'formats': {'pdf': {'allow_preview': True, 'allow_edit': True, 'allow_download': True}}})

    # ── 2. Full Format Matrix & Security Fixtures ────────────────────────────

    def test_full_format_matrix_and_security_fixtures(self) -> None:
        mount = self.root / 'cfs_all'
        mount.mkdir()
        cfs = CloudFsAdapter({('acme', 'root-all'): mount})
        svc = PreviewService(self.root / 'svc_fmt', cloud_fs_adapter=cfs)
        try:
            conn = svc.governance.create_connection(
                tenant_id='acme',
                payload={
                    'connection_id': 'cfs-all',
                    'backend_kind': 'cloud_fs',
                    'provider': 'local_fixture',
                    'mount_root_id': 'root-all',
                    'allowed_operations': ['read', 'overwrite', 'create_copy'],
                },
                actor_principal_id='admin',
            )
            svc.probe_storage_connection(tenant_id='acme', principal_id='admin', connection_id='cfs-all')
            svc.governance.transition_connection(
                tenant_id='acme', connection_id='cfs-all', target_state='active',
                expected_version=2, actor_principal_id='admin',
            )

            samples = {
                'app.py': (b'print("hello")\n', 'code'),
                'notes.txt': (b'plain text line\n', 'text'),
                'README.md': (b'# Title\n\nBody text\n', 'markdown'),
                'page.html': (b'<!doctype html><html><body><h1>Hi</h1></body></html>', 'html'),
                'icon.svg': (b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>', 'svg'),
                'data.json': (b'{"ok": true, "n": 42}', 'json'),
                'cfg.yaml': (b'name: veronica\nmode: safe\n', 'yaml'),
                'table.csv': (b'name,score\nalice,99\nbob,88\n', 'csv'),
                'table.tsv': (b'k\tv\nx\t1\n', 'tsv'),
                'pic.png': (_make_png(), 'image'),
                'doc.pdf': (_make_pdf(pages=2), 'pdf'),
                'clip.wav': (_make_wav(), 'audio'),
                'movie.mp4': (_make_mp4_stub(), 'video'),
                'report.docx': (_make_docx(), 'docx'),
                'deck.pptx': (_make_pptx(), 'pptx'),
                'sheet.xlsx': (_make_xlsx(), 'xlsx'),
                'writer.odt': (_make_odf('odt'), 'odt'),
                'impress.odp': (_make_odf('odp'), 'odp'),
                'calc.ods': (_make_odf('ods'), 'ods'),
                'blob.bin': (b'\x00\x01\x02\x03\xff\xfe', 'binary'),
            }

            for fname, (raw, expected_fmt) in samples.items():
                (mount / fname).write_bytes(raw)
                desc = svc.resolve_preview(
                    tenant_id='acme',
                    principal_id='alice',
                    source_payload={'kind': 'cloud_fs', 'tenant_id': 'acme', 'connection_id': 'cfs-all', 'relative_path': fname},
                )
                self.assertEqual(desc['representation']['format'], expected_fmt, f'format mismatch for {fname}')
                self.assertTrue(desc['allowed_actions']['render'], f'expected render=True for {fname}')
                if expected_fmt in ('xlsx', 'ods', 'csv', 'tsv'):
                    sheet = svc.get_sheet_resource(
                        tenant_id='acme', principal_id='alice', descriptor_id=desc['descriptor_id'], sheet_index=0
                    )
                    self.assertGreaterEqual(len(sheet['headers']), 2)
                if expected_fmt == 'xlsx':
                    self.assertEqual(desc['representation']['sheet_names'], ['Sales', 'Summary'])
                    self.assertTrue(sheet['has_formulas'])
                if expected_fmt in ('docx', 'pptx', 'odt', 'odp'):
                    ct, raw_pg, _ = svc.get_page_resource(
                        tenant_id='acme', principal_id='alice', descriptor_id=desc['descriptor_id'], page_index=1
                    )
                    self.assertTrue(ct.startswith(('image/png', 'application/json')))
                    self.assertGreater(len(raw_pg), 8)

            # Security negative fixtures
            # 1) Disguised ELF binary named chart.png
            det_elf = detect_real_format('chart.png', b'\x7fELF\x02\x01\x01\x00' + b'\x00' * 32)
            self.assertFalse(det_elf.safe_for_preview)
            self.assertEqual(det_elf.safety_reason, 'executable-binary-blocked')

            # 2) Playlist masquerading as video
            det_m3u = detect_real_format('clip.mp4', b'#EXTM3U\nhttp://evil.example/seg.ts\n')
            self.assertFalse(det_m3u.safe_for_preview)

            # 3) Office macro (vbaProject.bin) rejected
            macro_docx = _make_zip({'word/document.xml': b'<w:document/>', 'word/vbaProject.bin': b'bad'})
            det_macro = detect_real_format('macro.docx', macro_docx)
            self.assertFalse(det_macro.safe_for_preview)
            self.assertEqual(det_macro.safety_reason, 'office-macro-or-external-link-rejected')

            # 4) ZIP bomb compression ratio rejected
            bomb = _make_zip({'word/document.xml': b'A' * (4 * 1024 * 1024)})
            det_bomb = detect_real_format('bomb.docx', bomb)
            self.assertFalse(det_bomb.safe_for_preview)
            self.assertEqual(det_bomb.safety_reason, 'archive-compression-ratio-bomb')

            # 5) Dangerous YAML tag rejected
            det_yaml = detect_real_format('evil.yaml', b'cmd: !!python/object/apply:os.system ["id"]\n')
            self.assertFalse(det_yaml.safe_for_preview)

            # 6) Encrypted PDF rejected
            det_enc_pdf = detect_real_format('secret.pdf', _make_pdf(extra=b'/Encrypt 5 0 R\n'))
            self.assertFalse(det_enc_pdf.safe_for_preview)

            # 7) Cloud FS symlink escape & internal reserved filename (.veronica_*) rejected
            outside = self.root / 'outside_secret.txt'
            outside.write_text('TOP_SECRET', encoding='utf-8')
            os.symlink(outside, mount / 'escape.txt')
            with self.assertRaises(PermissionError):
                svc.resolve_preview(
                    tenant_id='acme',
                    principal_id='alice',
                    source_payload={'kind': 'cloud_fs', 'tenant_id': 'acme', 'connection_id': 'cfs-all', 'relative_path': 'escape.txt'},
                )
            with self.assertRaises(PermissionError):
                svc.resolve_preview(
                    tenant_id='acme',
                    principal_id='alice',
                    source_payload={'kind': 'cloud_fs', 'tenant_id': 'acme', 'connection_id': 'cfs-all', 'relative_path': '.veronica_write.lock'},
                )

            # 8) P0-01: HTML, SVG, PDF & Office MUST NOT be served inline on Studio same-origin content stream
            for unsafe_inline in ('page.html', 'icon.svg', 'doc.pdf', 'report.docx'):
                d_unsafe = svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={'kind': 'cloud_fs', 'tenant_id': 'acme', 'connection_id': 'cfs-all', 'relative_path': unsafe_inline},
                )
                with self.assertRaises(PreviewForbiddenError):
                    svc.open_content_stream(
                        tenant_id='acme', principal_id='alice', descriptor_id=d_unsafe['descriptor_id'], method='GET', download=False
                    )
                # Authorized download (attachment + application/octet-stream) remains permitted
                dl_stream = svc.open_content_stream(
                    tenant_id='acme', principal_id='alice', descriptor_id=d_unsafe['descriptor_id'], method='GET', download=True
                )
                self.assertEqual(dl_stream.status_code, 200)
                hdrs_map = dict(dl_stream.headers)
                self.assertEqual(hdrs_map.get('content-type'), 'application/octet-stream')
                self.assertTrue(hdrs_map.get('content-disposition', '').startswith('attachment;'))
                dl_stream.close()
        finally:
            svc.close()

    # ── 3. SSRF, IMDS, DNS Rebinding & Redirect Blocking ─────────────────────

    def test_object_storage_ssrf_imds_and_redirect_blocking(self) -> None:
        secrets = LogicalSecretRegistry()
        secrets.register_secret(
            'sec-imds-test',
            tenant_id='acme',
            service_identity='s3-bad',
            purpose='storage_object_access',
            auth_mode='s3_sigv4',
            secret_value='ak:sk',
            allowed_endpoints=('https://approved.s3.example.com',),
        )
        # P0-14: Credential bound to approved endpoint MUST reject resolution against a different endpoint
        with self.assertRaises(PermissionError):
            secrets.resolve_secret(
                'sec-imds-test',
                tenant_id='acme',
                service_identity='s3-bad',
                purpose='storage_object_access',
                auth_mode='s3_sigv4',
                target_endpoint='https://evil.attacker.example.com',
            )
        obj_adapter = ObjectStorageAdapter(secret_registry=secrets, allow_http_schemes=True)
        svc = PreviewService(self.root / 'svc_ssrf', secret_registry=secrets, object_storage_adapter=obj_adapter)
        try:
            # IMDS IP must ALWAYS fail closed even when allow_private_endpoint=True
            svc.governance.create_connection(
                tenant_id='acme',
                payload={
                    'connection_id': 's3-imds',
                    'backend_kind': 'object_storage',
                    'provider': 's3_compatible',
                    'endpoint_url': 'http://169.254.169.254',
                    'allowed_buckets': ['latest'],
                    'allow_private_endpoint': True,
                    'allowed_operations': ['read'],
                },
                actor_principal_id='admin',
            )
            probe = svc.probe_storage_connection(tenant_id='acme', principal_id='admin', connection_id='s3-imds')
            self.assertFalse(probe['probe']['ok'])
            self.assertIn('egress-ip-blocked', str(probe['probe']['error']))

            # Private IP blocked unless explicitly approved
            svc.governance.create_connection(
                tenant_id='acme',
                payload={
                    'connection_id': 's3-priv-unapproved',
                    'backend_kind': 'object_storage',
                    'provider': 'minio',
                    'endpoint_url': 'http://10.0.0.5:9000',
                    'allowed_buckets': ['docs'],
                    'allow_private_endpoint': False,
                    'allowed_operations': ['read'],
                },
                actor_principal_id='admin',
            )
            probe2 = svc.probe_storage_connection(tenant_id='acme', principal_id='admin', connection_id='s3-priv-unapproved')
            self.assertFalse(probe2['probe']['ok'])
            self.assertIn('egress-ip-blocked', str(probe2['probe']['error']))

            # 3xx redirect blocked
            s3_srv, _, port = _start_mock_s3_server()
            try:
                loop_adapter = ObjectStorageAdapter(
                    secret_registry=secrets,
                    allow_loopback_hosts=('127.0.0.1',),
                    allow_http_schemes=True,
                )
                conn_redir = svc.governance.create_connection(
                    tenant_id='acme',
                    payload={
                        'connection_id': 's3-redir',
                        'backend_kind': 'object_storage',
                        'provider': 'minio',
                        'endpoint_url': f'http://127.0.0.1:{port}/redirect-trap',
                        'allowed_buckets': ['docs'],
                        'allowed_operations': ['read'],
                    },
                    actor_principal_id='admin',
                )
                spec = svc.governance.get_connection('acme', 's3-redir')
                p_res = loop_adapter.probe(spec)
                self.assertFalse(p_res['ok'])
            finally:
                s3_srv.shutdown()
                s3_srv.server_close()
        finally:
            svc.close()

    # ── 4. Edit + CAS (428/409/412) + Idempotency + Immutable Delivery + Invalidation ──

    def test_edit_cas_idempotency_s3_cfs_and_immutable_delivery(self) -> None:
        s3_srv, s3_store, port = _start_mock_s3_server()
        mount = self.root / 'cfs_edit'
        mount.mkdir()
        (mount / 'doc.md').write_text('# Initial\n', encoding='utf-8')
        s3_store[('tenant-bkt', 'shared/note.txt')] = {
            'data': b'v1 text',
            'etag': hashlib.md5(b'v1 text').hexdigest(),
            'content_type': 'text/plain',
        }

        deliveries: Dict[str, Tuple[Dict[str, Any], bytes]] = {
            'rev_orig_1': (
                {'revision_id': 'rev_orig_1', 'filename': 'report.md', 'media_type': 'text/markdown', 'status': 'available'},
                b'# Original Delivery\n',
            )
        }
        published: List[Dict[str, Any]] = []

        def _delivery_resolver(**kw: Any) -> Tuple[Dict[str, Any], bytes]:
            return deliveries[kw['revision_id']]

        def _delivery_publisher(**kw: Any) -> Dict[str, Any]:
            new_rev = f'rev_new_{len(published) + 1}'
            deliveries[new_rev] = (
                {'revision_id': new_rev, 'filename': kw['filename'], 'media_type': 'text/markdown', 'status': 'available'},
                kw['data'],
            )
            row = {'revision_id': new_rev, 'source_revision_id': kw['source_revision_id']}
            published.append(row)
            return row

        secrets = LogicalSecretRegistry()
        secrets.register_secret(
            'sec-s3-edit',
            tenant_id='acme',
            service_identity='s3-main',
            purpose='storage_object_access',
            auth_mode='s3_sigv4',
            secret_value=json.dumps({'access_key': 'ak1', 'secret_key': 'sk1'}),
            allowed_endpoints=(f'http://127.0.0.1:{port}',),
        )
        obj_adapter = ObjectStorageAdapter(
            secret_registry=secrets,
            allow_loopback_hosts=('127.0.0.1',),
            allow_http_schemes=True,
        )
        cfs_adapter = CloudFsAdapter({('acme', 'root-edit'): mount})
        svc = PreviewService(
            self.root / 'svc_edit',
            secret_registry=secrets,
            object_storage_adapter=obj_adapter,
            cloud_fs_adapter=cfs_adapter,
            delivery_resolver=_delivery_resolver,
            delivery_publisher=_delivery_publisher,
            chunk_size=4096,
        )
        try:
            # Register active S3 & Cloud FS connections
            svc.governance.create_connection(
                tenant_id='acme',
                payload={
                    'connection_id': 's3-main',
                    'backend_kind': 'object_storage',
                    'provider': 'minio',
                    'logical_secret_id': 'sec-s3-edit',
                    'endpoint_url': f'http://127.0.0.1:{port}',
                    'allowed_buckets': ['tenant-bkt'],
                    'allowed_prefixes': ['shared'],
                    'allowed_operations': ['read', 'overwrite', 'create_copy'],
                    'supports_conditional_write': True,
                },
                actor_principal_id='admin',
            )
            svc.probe_storage_connection(tenant_id='acme', principal_id='admin', connection_id='s3-main')
            svc.governance.transition_connection(
                tenant_id='acme', connection_id='s3-main', target_state='active', expected_version=2, actor_principal_id='admin',
            )

            # Non-conditional S3 backend MUST disable in-place overwrite
            svc.governance.create_connection(
                tenant_id='acme',
                payload={
                    'connection_id': 's3-nocas',
                    'backend_kind': 'object_storage',
                    'provider': 's3_compatible',
                    'endpoint_url': f'http://127.0.0.1:{port}',
                    'allowed_buckets': ['tenant-bkt'],
                    'allowed_prefixes': ['shared'],
                    'allowed_operations': ['read', 'overwrite', 'create_copy'],
                    'supports_conditional_write': False,
                },
                actor_principal_id='admin',
            )
            svc.probe_storage_connection(tenant_id='acme', principal_id='admin', connection_id='s3-nocas')
            svc.governance.transition_connection(
                tenant_id='acme', connection_id='s3-nocas', target_state='active', expected_version=2, actor_principal_id='admin',
            )
            desc_nocas = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 's3-nocas', 'bucket': 'tenant-bkt', 'object_key': 'shared/note.txt'},
            )
            self.assertFalse(desc_nocas['allowed_actions']['edit_in_place'])
            self.assertNotIn('in_place_overwrite', desc_nocas['edit_capability']['save_modes'])

            # S3 conditional write: missing baseline -> 428
            desc_s3 = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 's3-main', 'bucket': 'tenant-bkt', 'object_key': 'shared/note.txt'},
            )
            with self.assertRaises(PreviewPreconditionRequiredError):
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=desc_s3['descriptor_id'],
                    payload={'save_mode': 'in_place_overwrite', 'content_utf8': 'v2 text', 'idempotency_key': 'idem-s3-missing-1'},
                )

            # Open an active stream BEFORE editing so we can verify lease revocation post-save
            stream = svc.open_content_stream(
                tenant_id='acme', principal_id='alice', descriptor_id=desc_s3['descriptor_id'], method='GET'
            )
            self.assertEqual(stream.status_code, 200)

            # Successful CAS overwrite on S3
            edit_res = svc.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=desc_s3['descriptor_id'],
                payload={
                    'save_mode': 'in_place_overwrite',
                    'content_utf8': 'v2 text',
                    'expected_version_token': desc_s3['representation']['version_token'],
                    'idempotency_key': 'idem-s3-write-001',
                },
            )
            self.assertTrue(edit_res['ok'])
            self.assertEqual(s3_store[('tenant-bkt', 'shared/note.txt')]['data'], b'v2 text')

            # Idempotent retry returns identical result without error even though old descriptor is invalidated
            replay_res = svc.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=desc_s3['descriptor_id'],
                payload={
                    'save_mode': 'in_place_overwrite',
                    'content_utf8': 'v2 text',
                    'expected_version_token': desc_s3['representation']['version_token'],
                    'idempotency_key': 'idem-s3-write-001',
                },
            )
            self.assertTrue(replay_res['idempotent_replay'])
            self.assertEqual(replay_res['descriptor_id'], edit_res['descriptor_id'])

            # Old descriptor & old stream lease are immediately revoked after save
            with self.assertRaises(PreviewForbiddenError):
                svc.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=desc_s3['descriptor_id'])
            with self.assertRaises(PermissionError):
                list(stream.chunks or ())

            # Concurrent S3 external write triggers 412 conflict on stale version
            desc_s3_v2 = edit_res['descriptor']
            s3_store[('tenant-bkt', 'shared/note.txt')]['data'] = b'external concurrent edit'
            s3_store[('tenant-bkt', 'shared/note.txt')]['etag'] = hashlib.md5(b'external concurrent edit').hexdigest()
            with self.assertRaises(PreviewPreconditionFailedError) as cm:
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=desc_s3_v2['descriptor_id'],
                    payload={
                        'save_mode': 'in_place_overwrite',
                        'content_utf8': 'my stale edit',
                        'expected_version_token': desc_s3_v2['representation']['version_token'],
                        'idempotency_key': 'idem-s3-conflict-1',
                    },
                )
            self.assertIn(cm.exception.status_code, (409, 412))

            # BP03R3 blocks writing malicious content (EICAR) before touching storage
            with self.assertRaises(PreviewForbiddenError):
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=desc_s3_v2['descriptor_id'],
                    payload={
                        'save_mode': 'in_place_overwrite',
                        'content_utf8': 'EICAR-STANDARD-ANTIVIRUS-TEST-FILE',
                        'expected_version_token': desc_s3_v2['representation']['version_token'],
                        'idempotency_key': 'idem-s3-eicar-001',
                    },
                )

            # Immutable delivery_revision MUST forbid in-place overwrite, allow save_as_new_revision & save_as_copy
            desc_del = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={'kind': 'delivery_revision', 'session_id': 'sess1', 'revision_id': 'rev_orig_1'},
            )
            self.assertFalse(desc_del['allowed_actions']['edit_in_place'])
            self.assertIn('save_as_new_revision', desc_del['edit_capability']['save_modes'])
            with self.assertRaises(PreviewMethodNotAllowedError):
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=desc_del['descriptor_id'],
                    payload={'save_mode': 'in_place_overwrite', 'content_utf8': 'illegal', 'idempotency_key': 'idem-del-illegal1'},
                )
            new_rev_res = svc.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=desc_del['descriptor_id'],
                payload={'save_mode': 'save_as_new_revision', 'content_utf8': '# Revised Delivery\n', 'idempotency_key': 'idem-del-newrev01'},
            )
            self.assertEqual(new_rev_res['new_revision_id'], 'rev_new_1')
            self.assertEqual(new_rev_res['source_revision_id'], 'rev_orig_1')
            # Original revision remains untouched
            self.assertEqual(deliveries['rev_orig_1'][1], b'# Original Delivery\n')

            # External save-as copy blocked by default policy (allow_external_save_as=False)
            with self.assertRaises(PreviewForbiddenError):
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=desc_del['descriptor_id'],
                    payload={
                        'save_mode': 'save_as_copy',
                        'content_utf8': '# Exported Copy\n',
                        'idempotency_key': 'idem-del-export01',
                        'target_source': {'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 's3-main', 'bucket': 'tenant-bkt', 'object_key': 'shared/exported.md'},
                    },
                )
            # Enable allow_external_save_as in tenant policy -> stale descriptor from policy v0 MUST be rejected (P0-10)
            svc.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={'expected_version': 0, 'policy': {'allow_external_save_as': True}, 'reason': 'approve-export'},
            )
            with self.assertRaisesRegex(PreviewForbiddenError, 'preview-policy-changed-re-resolve-required'):
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=desc_del['descriptor_id'],
                    payload={
                        'save_mode': 'save_as_copy',
                        'content_utf8': '# Exported Copy\n',
                        'idempotency_key': 'idem-del-export-stale',
                        'target_source': {'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 's3-main', 'bucket': 'tenant-bkt', 'object_key': 'shared/exported.md'},
                    },
                )
            # Re-resolve under policy v1 -> save_as_copy succeeds with create-only If-None-Match: *
            desc_del = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={'kind': 'delivery_revision', 'session_id': 's-del', 'revision_id': 'rev_orig_1'},
            )
            copy_res = svc.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=desc_del['descriptor_id'],
                payload={
                    'save_mode': 'save_as_copy',
                    'content_utf8': '# Exported Copy\n',
                    'idempotency_key': 'idem-del-export02',
                    'target_source': {'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 's3-main', 'bucket': 'tenant-bkt', 'object_key': 'shared/exported.md'},
                },
            )
            self.assertTrue(copy_res['ok'])
            self.assertEqual(s3_store[('tenant-bkt', 'shared/exported.md')]['data'], b'# Exported Copy\n')
            # Second create-only copy to existing key fails closed with 412 (If-None-Match: *)
            with self.assertRaises(PreviewPreconditionFailedError):
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=desc_del['descriptor_id'],
                    payload={
                        'save_mode': 'save_as_copy',
                        'content_utf8': '# Duplicate Copy\n',
                        'idempotency_key': 'idem-del-export03',
                        'target_source': {'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 's3-main', 'bucket': 'tenant-bkt', 'object_key': 'shared/exported.md'},
                    },
                )
        finally:
            svc.close()
            s3_srv.shutdown()
            s3_srv.server_close()

    # ── 5. Opaque ETag Isolation, Chunk Integrity & BP03R2 Erasure ───────────

    def test_cross_session_opaque_etag_chunk_tamper_and_bp03r2_erasure(self) -> None:
        payload = bytes(range(256)) * 200  # 51,200 bytes across multiple 8 KiB chunks
        files = {'/mnt/user-data/workspace/data.bin': payload}

        def _sbx_resolver(**kw: Any) -> dict:
            raw = files[kw['path']]
            return {'raw_bytes': raw, 'version_token': f'sbx:{hashlib.sha256(raw).hexdigest()[:32]}:{len(raw)}'}

        svc = PreviewService(self.root / 'svc_erasure', sandbox_resolver=_sbx_resolver, chunk_size=8192)
        try:
            d1 = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 'sess-A', 'path': '/mnt/user-data/workspace/data.bin'},
            )
            d2 = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 'sess-B', 'path': '/mnt/user-data/workspace/data.bin'},
            )
            # Identical bytes across two sessions MUST produce distinct opaque ETags, representation IDs & scoped digests
            self.assertNotEqual(d1['representation']['etag'], d2['representation']['etag'])
            self.assertNotEqual(d1['representation']['representation_id'], d2['representation']['representation_id'])
            self.assertNotEqual(d1['representation']['content_digest'], d2['representation']['content_digest'])

            # Cross-principal & cross-tenant access to descriptor MUST fail closed with uniform code
            with self.assertRaises(PreviewForbiddenError) as c1:
                svc.get_descriptor(tenant_id='acme', principal_id='bob', descriptor_id=d1['descriptor_id'])
            with self.assertRaises(PreviewForbiddenError) as c2:
                svc.get_descriptor(tenant_id='other-tenant', principal_id='alice', descriptor_id=d1['descriptor_id'])
            self.assertEqual(str(c1.exception), str(c2.exception))

            # Tamper with a stored chunk on disk -> verified range read detects corruption and aborts
            chunk_files = sorted((self.root / 'svc_erasure' / 'preview_service' / 'derived' / 'chunks').rglob('chunk_000001.enc'))
            self.assertGreaterEqual(len(chunk_files), 1)
            target_chunk = chunk_files[0]
            os.chmod(target_chunk, 0o600)
            corrupted = bytearray(target_chunk.read_bytes())
            corrupted[-1] ^= 0xFF
            target_chunk.write_bytes(bytes(corrupted))

            stream_corrupt = svc.open_content_stream(
                tenant_id='acme', principal_id='alice', descriptor_id=d1['descriptor_id'], method='GET', download=True
            )
            with self.assertRaises(PermissionError):
                b''.join(stream_corrupt.chunks or ())

            # BP03R2 erasure with simulated transient cleanup failure -> `cleanup_pending`, then restart/replay -> `verified_erased`
            orig_hooks = list(svc.keys._cleanup_hooks)

            def _failing_hook(t: str, s: str, g: int) -> None:
                raise OSError('transient-storage-io-error')

            svc.keys.set_cleanup_hook(_failing_hook)
            er_pending = svc.erase_session_previews(
                tenant_id='acme', session_id='sess-B', actor_principal_id='alice', reason='gdpr-delete'
            )
            self.assertTrue(er_pending['access_blocked'])
            self.assertTrue(er_pending['cleanup_pending'])
            self.assertFalse(er_pending['verified_erased'])
            with self.assertRaises(PreviewForbiddenError):
                svc.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=d2['descriptor_id'])
            # P0-04: Persistent erasure barrier blocks re-resolving an erased session into a new generation
            with self.assertRaises(PreviewForbiddenError):
                svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 'sess-B', 'path': '/mnt/user-data/workspace/data.bin'},
                )

            # Close & reopen a fresh PreviewService instance (true restart recovery replay)
            svc.keys._cleanup_hooks = orig_hooks
            svc.close()
            svc = PreviewService(self.root / 'svc_erasure', sandbox_resolver=_sbx_resolver, chunk_size=8192)
            er_done = svc.get_session_erasure_status(tenant_id='acme', session_id='sess-B')
            self.assertTrue(er_done['verified_erased'])
            self.assertFalse(er_done['cleanup_pending'])
            # Verify descriptors table physically purged for sess-B (P0-03)
            rem = svc._db.execute("SELECT COUNT(*) FROM preview_descriptors WHERE scope_id = 'session:sess-B'").fetchone()[0]
            self.assertEqual(rem, 0)
        finally:
            svc.close()

    # ── 6. Native HTTP + ASGI RFC 9110 Range + Sig v2 Header Tamper ──────────

    def test_http_and_asgi_range_rfc9110_and_sig_v2_binding(self) -> None:
        secret = 'test-preview-interservice-secret-32'
        rt = MultiTenantPlatformRuntime(self.root / 'rt_http')
        mount = self.root / 'cfs_http'
        mount.mkdir()
        sample_bytes = bytes((i % 251 for i in range(40_000)))
        (mount / 'stream.wav').write_bytes(_make_wav(duration_ms=500) + sample_bytes)
        full_bytes = (mount / 'stream.wav').read_bytes()

        rt.preview_service.cloud_fs.register_mount_root('http-root', mount, tenant_id='acme')
        rt.preview_service.governance.create_connection(
            tenant_id='acme',
            payload={
                'connection_id': 'cfs-http',
                'backend_kind': 'cloud_fs',
                'provider': 'local_fixture',
                'mount_root_id': 'http-root',
                'allowed_operations': ['read', 'overwrite', 'create_copy'],
            },
            actor_principal_id='admin',
        )
        rt.preview_service.probe_storage_connection(tenant_id='acme', principal_id='admin', connection_id='cfs-http')
        rt.preview_service.governance.transition_connection(
            tenant_id='acme', connection_id='cfs-http', target_state='active', expected_version=2, actor_principal_id='admin',
        )

        # Start native HTTP server with Sig v2 verifier
        verifier_http = InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore())
        srv = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), _make_multitenant_handler(rt, hmac_verifier=verifier_http))
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        # Also build ASGI 3.0 adapter over the SAME runtime
        verifier_asgi = HmacSignatureAdapter(InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore()))
        asgi = MultiTenantAsgiAdapter(rt, signature_verifier=verifier_asgi)

        try:
            def _signed_http(method: str, path: str, body: bytes = b'', extra: dict[str, str] | None = None, *, omit_from_sig: set[str] | None = None) -> Tuple[int, Dict[str, str], bytes]:
                bound = {'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice'}
                for k, v in (extra or {}).items():
                    if not (omit_from_sig and k in omit_from_sig):
                        bound[k] = v
                hdrs = sign_worker_dispatch_headers(secret=secret, method=method, path=path, body=body, bound_headers=bound)
                for k, v in (extra or {}).items():
                    if omit_from_sig and k in omit_from_sig:
                        hdrs[k] = v
                if body:
                    hdrs['Content-Type'] = 'application/json'
                req = urlrequest.Request(f'http://127.0.0.1:{port}{path}', data=body if body else None, headers=hdrs, method=method)
                try:
                    with urlrequest.urlopen(req, timeout=10) as resp:
                        return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
                except urlerror.HTTPError as e:
                    return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()

            # 1) Resolve preview over native HTTP
            resolve_body = json.dumps({
                'source': {'kind': 'cloud_fs', 'tenant_id': 'acme', 'connection_id': 'cfs-http', 'relative_path': 'stream.wav'}
            }).encode('utf-8')
            st, _, raw_desc = _signed_http('POST', '/v1/tenants/acme/preview/resolve', resolve_body)
            self.assertEqual(st, 200)
            desc = json.loads(raw_desc.decode('utf-8'))
            did = desc['descriptor_id']
            etag = desc['representation']['etag']
            content_path = f'/v1/tenants/acme/preview/descriptors/{did}/content'

            # 2) Unsigned Range header tampering MUST fail closed with 401
            st_tamper, _, _ = _signed_http('GET', content_path, extra={'Range': 'bytes=0-100'}, omit_from_sig={'Range'})
            self.assertEqual(st_tamper, 401)

            # 3) Signed Range 206 exact byte match over native HTTP
            st_206, h_206, b_206 = _signed_http('GET', content_path, extra={'Range': 'bytes=100-599'})
            self.assertEqual(st_206, 206)
            self.assertEqual(h_206.get('content-range'), f'bytes 100-599/{len(full_bytes)}')
            self.assertEqual(h_206.get('x-content-type-options'), 'nosniff')
            self.assertEqual(h_206.get('cross-origin-resource-policy'), 'same-origin')
            self.assertEqual(b_206, full_bytes[100:600])

            # 4) Weak If-Range ignores Range and returns full 200
            st_ir, _, b_ir = _signed_http('GET', content_path, extra={'Range': 'bytes=0-15', 'If-Range': f'W/{etag}'})
            self.assertEqual(st_ir, 200)
            self.assertEqual(b_ir, full_bytes)

            # 5) Mismatched If-Match returns 412; matching If-None-Match returns 304
            st_412, _, _ = _signed_http('GET', content_path, extra={'If-Match': '"wrong-etag"'})
            self.assertEqual(st_412, 412)
            st_304, _, b_304 = _signed_http('GET', content_path, extra={'If-None-Match': etag})
            self.assertEqual(st_304, 304)
            self.assertEqual(b_304, b'')

            # 6) Unsatisfiable Range returns 416 with Content-Range: bytes */<total>
            st_416, h_416, _ = _signed_http('GET', content_path, extra={'Range': f'bytes={len(full_bytes) + 10}-'})
            self.assertEqual(st_416, 416)
            self.assertEqual(h_416.get('content-range'), f'bytes */{len(full_bytes)}')

            # 7) HEAD ignores Range and returns zero body
            st_head, h_head, b_head = _signed_http('HEAD', content_path, extra={'Range': 'bytes=0-99'})
            self.assertEqual(st_head, 200)
            self.assertEqual(b_head, b'')
            self.assertEqual(h_head.get('content-length'), str(len(full_bytes)))

            # 8) Verify exact same Range 206 + streaming through ASGI 3.0 adapter
            async def _run_asgi_range() -> Tuple[int, Dict[str, str], bytes]:
                bound = {'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice', 'Range': 'bytes=50-249'}
                hdrs = sign_worker_dispatch_headers(secret=secret, method='GET', path=content_path, body=b'', bound_headers=bound)
                scope = {
                    'type': 'http',
                    'method': 'GET',
                    'path': content_path,
                    'query_string': b'',
                    'headers': [(k.lower().encode('latin-1'), v.encode('latin-1')) for k, v in hdrs.items()],
                }
                sent_status = 0
                sent_headers: Dict[str, str] = {}
                chunks: List[bytes] = []

                async def _recv() -> dict:
                    return {'type': 'http.request', 'body': b'', 'more_body': False}

                async def _send(ev: dict) -> None:
                    nonlocal sent_status, sent_headers
                    if ev['type'] == 'http.response.start':
                        sent_status = int(ev['status'])
                        sent_headers = {k.decode('latin-1').lower(): v.decode('latin-1') for k, v in ev['headers']}
                    elif ev['type'] == 'http.response.body':
                        chunks.append(bytes(ev.get('body') or b''))

                await asgi(scope, _recv, _send)
                return sent_status, sent_headers, b''.join(chunks)

            a_st, a_hdrs, a_body = asyncio.run(_run_asgi_range())
            self.assertEqual(a_st, 206)
            self.assertEqual(a_hdrs.get('content-range'), f'bytes 50-249/{len(full_bytes)}')
            self.assertEqual(a_body, full_bytes[50:250])
        finally:
            srv.shutdown()
            srv.server_close()
            rt.close()

    # ── 7. Boundary-3 Isolated Worker Service (Sig v2 + Process Tree Reap) ───

    def test_boundary3_worker_sig_v2_and_process_tree_reap(self) -> None:
        worker_secret = 'boundary-3-worker-shared-secret-32'
        srv = create_preview_worker_server(host='127.0.0.1', port=0, shared_secret=worker_secret)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            client = RemotePreviewWorkerClient(base_url=f'http://127.0.0.1:{port}', shared_secret=worker_secret)
            res = client.probe_and_convert(
                tenant_id='acme',
                session_id='sess-w1',
                job_id='pjob_test_1',
                attempt=1,
                source_version='v1',
                policy_version=1,
                filename='sales.xlsx',
                data=_make_xlsx(),
                detected_format='xlsx',
                max_pages=20,
            )
            self.assertTrue(res['ok'])
            self.assertEqual(res['sheet_names'], ['Sales', 'Summary'])

            # Wrong secret MUST fail closed with 401
            bad_client = RemotePreviewWorkerClient(base_url=f'http://127.0.0.1:{port}', shared_secret='wrong-secret-value-1234')
            with self.assertRaises(urlerror.HTTPError) as cm:
                bad_client.probe_and_convert(
                    tenant_id='acme', session_id='sess-w1', job_id='pjob_test_2', attempt=1,
                    source_version='v1', policy_version=1, filename='sales.xlsx', data=_make_xlsx(),
                    detected_format='xlsx', max_pages=20,
                )
            self.assertEqual(cm.exception.code, 401)
        finally:
            srv.shutdown()
            srv.server_close()

        # Process tree timeout kills parent & child process group cleanly
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            with self.assertRaises(TimeoutError):
                run_isolated_command(
                    [sys.executable, '-B', '-c', 'import subprocess, time; subprocess.Popen(["sleep", "30"]); time.sleep(30)'],
                    cwd=p,
                    task_home=p,
                    timeout_seconds=0.35,
                )

    # ── 8. Tenant Default + App Override Policy CAS & Inheritance Tombstone ──

    def test_tenant_and_app_policy_cas_and_inheritance(self) -> None:
        svc = PreviewService(self.root / 'svc_pol')
        try:
            # Update tenant default (v0 -> v1)
            r1 = svc.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={'expected_version': 0, 'policy': {'max_pages': 40, 'allow_external_save_as': True}, 'reason': 'init'},
            )
            self.assertEqual(r1['scope_version'], 1)
            self.assertEqual(r1['effective']['max_pages'], 40)

            # App override (v0 -> v1)
            r_app = svc.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={'app_id': 'finance-app', 'expected_version': 0, 'policy': {'max_pages': 10}, 'reason': 'tight'},
            )
            self.assertEqual(r_app['source'], 'app_override')
            self.assertEqual(r_app['effective']['max_pages'], 10)
            self.assertTrue(r_app['effective']['allow_external_save_as'])

            # Stale CAS fails with conflict
            from veronica.adapters.storage_connection_store import PreviewGovernanceConflictError
            with self.assertRaises(PreviewGovernanceConflictError):
                svc.put_preview_policy(
                    tenant_id='acme', principal_id='admin',
                    payload={'app_id': 'finance-app', 'expected_version': 0, 'policy': {'max_pages': 20}},
                )

            # Revert app to inherit tenant default (tombstone v1 -> v2)
            r_inh = svc.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={'app_id': 'finance-app', 'expected_version': 1, 'inherit': True, 'reason': 'reset'},
            )
            self.assertEqual(r_inh['source'], 'tenant_default')
            self.assertEqual(r_inh['scope_version'], 2)
            self.assertEqual(r_inh['effective']['max_pages'], 40)
        finally:
            svc.close()

    # ── 9. P0-02 & P0-06 RBAC Positive Default-Deny & Cross-Principal Erasure Guard ──

    def test_rbac_default_deny_and_cross_principal_erasure_blocked(self) -> None:
        from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
        from veronica.adapters.storage_connection_store import PreviewGovernanceConflictError

        rbac = StaticTenantRbacPolicy({'acme': {'admin': ['tenant_admin'], 'alice': ['agent_operator'], 'bob': ['agent_operator']}})
        rt = MultiTenantPlatformRuntime(self.root / 'rt_rbac', rbac_policy=rbac)
        try:
            # Unlisted principal 'mallory' has empty permissions -> MUST be rejected for storage list & preview
            from veronica.preview_http_router import dispatch_preview_http_request
            r_list = dispatch_preview_http_request(
                rt, method='GET', path='/v1/tenants/acme/storage/connections', headers={}, raw_body=b'',
                caller_tenant='acme', caller_principal='mallory',
            )
            self.assertIsNotNone(r_list)
            self.assertEqual(r_list.status_code, 403)

            # Manual draft -> verified transition MUST be rejected (P1-10)
            rt.preview_service.governance.create_connection(
                tenant_id='acme',
                payload={'connection_id': 'c-manual', 'backend_kind': 'cloud_fs', 'provider': 'local_fixture', 'mount_root_id': 'm1'},
                actor_principal_id='admin',
            )
            with self.assertRaises(PreviewGovernanceConflictError):
                rt.preview_service.governance.transition_connection(
                    tenant_id='acme', connection_id='c-manual', target_state='verified',
                    expected_version=1, actor_principal_id='admin',
                )

            # Create session owned by alice; bob (same tenant, different principal) MUST NOT erase or inspect alice's session (P0-02)
            rt.issue_agent_grant('acme', 'admin', 'acme', {
                'grant_id': 'g-alice-only',
                'principal_id': 'alice',
                'allowed_models': ['m'],
                'budget_token_limit': 100000,
            })
            sess_a = rt.create_agent_session('acme', 'alice', 'acme', {
                'session_id': 'sess-alice-only',
                'grant_id': 'g-alice-only',
            })
            self.assertEqual(sess_a['session_id'], 'sess-alice-only')
            r_erase_bob = dispatch_preview_http_request(
                rt, method='POST', path='/v1/tenants/acme/preview/sessions/sess-alice-only/erase',
                headers={}, raw_body=b'{"reason":"malicious"}',
                caller_tenant='acme', caller_principal='bob',
            )
            self.assertIsNotNone(r_erase_bob)
            self.assertEqual(r_erase_bob.status_code, 403)
            r_stat_bob = dispatch_preview_http_request(
                rt, method='GET', path='/v1/tenants/acme/preview/erasure/sess-alice-only',
                headers={}, raw_body=b'',
                caller_tenant='acme', caller_principal='bob',
            )
            self.assertIsNotNone(r_stat_bob)
            self.assertEqual(r_stat_bob.status_code, 403)
            # Alice's session remains active (not erased by bob's attempt)
            self.assertFalse(rt.preview_service.keys.is_erased('acme', 'session:sess-alice-only'))
        finally:
            rt.close()

    def test_fail_closed_worker_mode_shared_pg_and_erasure_purges_idempotency(self) -> None:
        # 1. VERONICA_PREVIEW_REQUIRE_SHARED_PG=1 MUST fail closed when no shared PG store is injected (P0-14)
        old_pg = os.environ.get('VERONICA_PREVIEW_REQUIRE_SHARED_PG')
        os.environ['VERONICA_PREVIEW_REQUIRE_SHARED_PG'] = '1'
        try:
            with self.assertRaisesRegex(RuntimeError, 'preview-shared-postgres-adapter-required'):
                PreviewService(self.root / 'svc_pg_guard')
        finally:
            if old_pg is None:
                os.environ.pop('VERONICA_PREVIEW_REQUIRE_SHARED_PG', None)
            else:
                os.environ['VERONICA_PREVIEW_REQUIRE_SHARED_PG'] = old_pg

        # 2. VERONICA_PREVIEW_WORKER_MODE=remote_required MUST fail closed when remote worker is unconfigured (P0-13)
        old_mode = os.environ.get('VERONICA_PREVIEW_WORKER_MODE')
        old_url = os.environ.pop('VERONICA_PREVIEW_WORKER_URL', None)
        old_sec = os.environ.pop('VERONICA_PREVIEW_WORKER_SECRET', None)
        os.environ['VERONICA_PREVIEW_WORKER_MODE'] = 'remote_required'
        try:
            with self.assertRaisesRegex(RuntimeError, 'preview-remote-worker-misconfigured'):
                PreviewService(self.root / 'svc_remote_guard')
        finally:
            if old_mode is None:
                os.environ.pop('VERONICA_PREVIEW_WORKER_MODE', None)
            else:
                os.environ['VERONICA_PREVIEW_WORKER_MODE'] = old_mode
            if old_url is not None:
                os.environ['VERONICA_PREVIEW_WORKER_URL'] = old_url
            if old_sec is not None:
                os.environ['VERONICA_PREVIEW_WORKER_SECRET'] = old_sec

        # 3. Erasure MUST physically purge edit_idempotency receipts & descriptor_sealed (P0-03 & P0-11)
        files = {'/mnt/user-data/workspace/note.md': b'# hello\n'}

        def _sbx_res(**kw: Any) -> dict:
            raw = files[kw['path']]
            return {'raw_bytes': raw, 'version_token': f'sbx:{hashlib.sha256(raw).hexdigest()[:32]}:{len(raw)}'}

        def _sbx_wr(**kw: Any) -> dict:
            files[kw['path']] = kw['data']
            raw = kw['data']
            return {'version_token': f'sbx:{hashlib.sha256(raw).hexdigest()[:32]}:{len(raw)}'}

        svc_e = PreviewService(self.root / 'svc_idem_erase', sandbox_resolver=_sbx_res, sandbox_writer=_sbx_wr)
        try:
            d = svc_e.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 's-erase-idem', 'path': '/mnt/user-data/workspace/note.md'},
            )
            r1 = svc_e.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=d['descriptor_id'],
                payload={
                    'save_mode': 'in_place_overwrite',
                    'content_utf8': '# updated\n',
                    'expected_version_token': d['edit_capability']['version_token'],
                    'idempotency_key': 'idem-erase-check-01',
                },
            )
            self.assertTrue(r1['ok'])
            svc_e.erase_session_previews(tenant_id='acme', actor_principal_id='alice', session_id='s-erase-idem', reason='gdpr')
            # Both descriptors and edit_idempotency records for the erased scope must be physically gone
            d_cnt = svc_e._db.execute(
                "SELECT COUNT(*) FROM preview_descriptors WHERE tenant_id = 'acme' AND scope_id = 'session:s-erase-idem'"
            ).fetchone()[0]
            i_cnt = svc_e._db.execute(
                "SELECT COUNT(*) FROM edit_idempotency WHERE tenant_id = 'acme' AND scope_id = 'session:s-erase-idem'"
            ).fetchone()[0]
            self.assertEqual(d_cnt, 0)
            self.assertEqual(i_cnt, 0)
        finally:
            svc_e.close()

    def test_artifact_delivery_publish_previous_revision_preserves_lineage_and_active_catalog(self) -> None:
        # P0-09: Verify ArtifactDelivery.publish(..., previous_revision=...) binds to active branch catalog
        import base64
        import shlex
        from veronica.artifact_delivery import ArtifactDelivery
        from veronica.adapters.sandbox_file_worker import operate

        sbx = self.root / 'del_sbx'
        (sbx / 'outputs' / '.preview-rev-abc123').mkdir(parents=True)
        (sbx / 'outputs' / 'report.md').write_text('# v1\n', encoding='utf-8')
        (sbx / 'outputs' / '.preview-rev-abc123' / 'report.md').write_text('# v2 edited\n', encoding='utf-8')

        def _exec(command, **kwargs):
            req = json.loads(base64.b64decode(shlex.split(command)[-1]))
            return {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, sbx))}}}

        delivery = ArtifactDelivery(self.root / 'del_store', ('acme', 'alice', 's-rev'), lambda: True)
        orig = delivery.publish('/mnt/user-data/outputs/report.md', _exec, key='k1', turn_id='t1', call_id='c1')
        active_msgs = [{'role': 'tool', 'entry_id': 'e1', 'turn_id': 't1', 'tool_call_id': 'c1'}]
        cat1 = delivery.catalog(active_msgs)
        self.assertEqual(len(cat1), 1)
        self.assertEqual(cat1[0]['revision_id'], orig['revision_id'])

        revised = delivery.publish(
            '/mnt/user-data/outputs/.preview-rev-abc123/report.md',
            _exec,
            key='preview-edit:idem-1',
            turn_id='t1',
            call_id='c1',
            previous_revision=orig['revision_id'],
        )
        self.assertEqual(revised['status'], 'available')
        self.assertEqual(revised['artifact_id'], orig['artifact_id'])
        self.assertEqual(revised['previous'], orig['revision_id'])
        cat2 = delivery.catalog(active_msgs)
        rev_ids = [r['revision_id'] for r in cat2]
        self.assertIn(orig['revision_id'], rev_ids)
        self.assertIn(revised['revision_id'], rev_ids)
        # Switching to a branch without entry e1 hides BOTH revisions
        self.assertEqual(delivery.catalog([{'role': 'tool', 'entry_id': 'e-other', 'turn_id': 't2', 'tool_call_id': 'c2'}]), [])
        # Original file in /mnt/user-data/outputs/report.md was never overwritten
        self.assertEqual((sbx / 'outputs' / 'report.md').read_text(encoding='utf-8'), '# v1\n')

    def test_second_pass_hardening_regressions(self) -> None:
        import sqlite3
        from veronica.adapters.preview_derived_store import SessionGenerationKeyStore
        from veronica.adapters.sandbox_boundary import SandboxBoundaryError

        # 1. NEW-P1-01: Worker remote response with policy_version=0 MUST succeed (not be coerced to -1)
        sec = 'worker-zero-pv-secret-123456'
        wsrv = create_preview_worker_server(host='127.0.0.1', port=0, shared_secret=sec)
        wport = wsrv.server_address[1]
        wt = threading.Thread(target=wsrv.serve_forever, daemon=True)
        wt.start()
        try:
            client = RemotePreviewWorkerClient(base_url=f'http://127.0.0.1:{wport}', shared_secret=sec)
            res0 = client.probe_and_convert(
                tenant_id='acme', session_id='s0', job_id='j0', attempt=1,
                source_version='v1', policy_version=0, filename='sheet.csv',
                data=b'a,b\n1,2\n', detected_format='csv', max_pages=10,
            )
            self.assertTrue(res0['ok'])
            self.assertEqual(res0['policy_version'], 0)
        finally:
            wsrv.shutdown()
            wsrv.server_close()

        # 2. NEW-P0-03: KeyStore with NO cleanup hooks MUST stay cleanup_pending (never falsely verified_erased)
        ks_only = SessionGenerationKeyStore(self.root / 'ks_no_hooks.sqlite')
        try:
            ks_only.current_generation('acme', 'session:s-nohook')
            st = ks_only.erase_scope('acme', 'session:s-nohook', reason='fallback-test')
            self.assertEqual(st['state'], 'cleanup_pending')
            self.assertTrue(ks_only.is_erased('acme', 'session:s-nohook'))
        finally:
            ks_only.close()

        # 3. NEW-P0-05: Legacy plaintext descriptors.sqlite MUST be purged & migrated on startup
        legacy_dir = self.root / 'legacy_mig'
        (legacy_dir / 'preview_service').mkdir(parents=True)
        ldb = sqlite3.connect(str(legacy_dir / 'preview_service' / 'descriptors.sqlite'))
        with ldb:
            ldb.execute('CREATE TABLE preview_descriptors (descriptor_id TEXT PRIMARY KEY, descriptor_json TEXT)')
            ldb.execute("INSERT INTO preview_descriptors VALUES ('old1', '{\"inline_text\":\"SECRET_PLAINTEXT\"}')")
            ldb.execute('CREATE TABLE edit_idempotency (id TEXT PRIMARY KEY, result_json TEXT)')
            ldb.execute("INSERT INTO edit_idempotency VALUES ('k1', '{\"inline_text\":\"SECRET_RESULT\"}')")
        ldb.close()
        svc_mig = PreviewService(legacy_dir)
        try:
            cols_d = {r['name'] for r in svc_mig._db.execute('PRAGMA table_info(preview_descriptors)').fetchall()}
            cols_i = {r['name'] for r in svc_mig._db.execute('PRAGMA table_info(edit_idempotency)').fetchall()}
            self.assertIn('descriptor_sealed', cols_d)
            self.assertNotIn('descriptor_json', cols_d)
            self.assertIn('receipt_json', cols_i)
            self.assertNotIn('result_json', cols_i)
            self.assertEqual(svc_mig._db.execute('SELECT COUNT(*) FROM preview_descriptors').fetchone()[0], 0)
        finally:
            svc_mig.close()

        # 4. NEW-P0-02: Updating tenant default policy MUST immediately invalidate inherited app descriptors
        files = {'/mnt/user-data/workspace/app.txt': b'hello\n'}
        svc_pol = PreviewService(
            self.root / 'svc_inh_pol',
            sandbox_resolver=lambda **kw: {'raw_bytes': files[kw['path']], 'version_token': 'sbx:v1:6'},
        )
        try:
            d_app = svc_pol.resolve_preview(
                tenant_id='acme', principal_id='alice', app_id='app-inh',
                source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/app.txt'},
            )
            svc_pol.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={'expected_version': 0, 'policy': {'max_pages': 25}, 'reason': 'tighten-default'},
            )
            with self.assertRaisesRegex(PreviewForbiddenError, 'preview-policy-changed-re-resolve-required'):
                svc_pol.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=d_app['descriptor_id'])

            # 5. NEW-P1-11: Changing allowed_buckets on active connection reverts state to draft
            c = svc_pol.governance.create_connection(
                tenant_id='acme',
                payload={
                    'connection_id': 'c-s3-reprobe',
                    'backend_kind': 'object_storage',
                    'provider': 's3',
                    'endpoint_url': 'https://s3.example.com',
                    'logical_secret_id': 'sec-1',
                    'allowed_buckets': ['bkt-a'],
                },
                actor_principal_id='admin',
            )
            spec = svc_pol.governance.get_connection('acme', 'c-s3-reprobe')
            c_probed = svc_pol.governance.record_probe_result(
                tenant_id='acme', connection_id='c-s3-reprobe',
                probe_result={'ok': True, 'latency_ms': 5},
                actor_principal_id='admin',
                expected_version=c['version'],
                expected_config_digest=svc_pol.governance.connection_config_digest(spec),
            )
            c_act = svc_pol.governance.transition_connection(
                tenant_id='acme', connection_id='c-s3-reprobe', target_state='active',
                expected_version=c_probed['version'], actor_principal_id='admin',
            )
            self.assertEqual(c_act['state'], 'active')
            c_upd = svc_pol.governance.update_connection(
                tenant_id='acme', connection_id='c-s3-reprobe', expected_version=c_act['version'],
                patch={'allowed_buckets': ['bkt-a', 'bkt-b']}, actor_principal_id='admin',
            )
            self.assertEqual(c_upd['state'], 'draft')

            # 6. NEW-P1-12: Inline-truncated text (> HARD_MAX_INLINE_BYTES) MUST be readonly
            from veronica.preview_contract import HARD_MAX_INLINE_BYTES
            big_txt = b'x' * (HARD_MAX_INLINE_BYTES + 100)
            svc_big = PreviewService(
                self.root / 'svc_big_trunc',
                sandbox_resolver=lambda **kw: {'raw_bytes': big_txt, 'version_token': f'sbx:big:{len(big_txt)}'},
            )
            try:
                d_big = svc_big.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's-big', 'path': '/mnt/user-data/workspace/big.txt'},
                )
                self.assertTrue(d_big['representation']['truncated'])
                self.assertEqual(d_big['edit_capability']['edit_mode'], 'none')
                self.assertEqual(d_big['edit_capability']['readonly_reason'], 'truncated-preview-readonly')
            finally:
                svc_big.close()

            # 7. NEW-P1-04: Ambiguous storage write failure transitions idempotency to needs_reconciliation (409)
            def _flaky_writer(**kw: Any) -> dict:
                raise TimeoutError('upstream-write-timeout')

            svc_rec = PreviewService(
                self.root / 'svc_reconcile',
                sandbox_resolver=lambda **kw: {'raw_bytes': b'hi\n', 'version_token': 'sbx:hi:3'},
                sandbox_writer=_flaky_writer,
            )
            try:
                d_rec = svc_rec.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's-rec', 'path': '/mnt/user-data/workspace/hi.txt'},
                )
                with self.assertRaises(TimeoutError):
                    svc_rec.apply_edit(
                        tenant_id='acme', principal_id='alice', descriptor_id=d_rec['descriptor_id'],
                        payload={
                            'save_mode': 'in_place_overwrite',
                            'content_utf8': 'bye\n',
                            'expected_version_token': 'sbx:hi:3',
                            'idempotency_key': 'idem-reconcile-01',
                        },
                    )
                with self.assertRaisesRegex(PreviewPreconditionFailedError, 'preview-edit-needs-reconciliation'):
                    svc_rec.apply_edit(
                        tenant_id='acme', principal_id='alice', descriptor_id=d_rec['descriptor_id'],
                        payload={
                            'save_mode': 'in_place_overwrite',
                            'content_utf8': 'bye\n',
                            'expected_version_token': 'sbx:hi:3',
                            'idempotency_key': 'idem-reconcile-01',
                        },
                    )
            finally:
                svc_rec.close()

            # 8. External file update v1 -> v2 MUST resolve cleanly (no stale source_versions lockout)
            ext_ver = {'v': 'sbx:v1:6', 'raw': b'hello\n'}
            svc_ext = PreviewService(
                self.root / 'svc_ext_update',
                sandbox_resolver=lambda **kw: {'raw_bytes': ext_ver['raw'], 'version_token': ext_ver['v']},
                app_id_resolver=lambda **kw: None,
            )
            try:
                d_v1 = svc_ext.resolve_preview(
                    tenant_id='acme', principal_id='alice', app_id='spoofed-client-app',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's-ext', 'path': '/mnt/user-data/workspace/ext.txt'},
                )
                self.assertEqual(d_v1['representation']['version_token'], 'sbx:v1:6')
                # NEW-P0-01: Session-scoped authoritative resolver returning None MUST NOT fall back to spoofed client app_id
                row_v1 = svc_ext._db.execute(
                    'SELECT app_id FROM preview_descriptors WHERE descriptor_id = ?', (d_v1['descriptor_id'],)
                ).fetchone()
                self.assertIsNone(row_v1['app_id'])
                # External update outside apply_edit -> v2 resolves cleanly
                ext_ver['v'] = 'sbx:v2:8'
                ext_ver['raw'] = b'updated\n'
                d_v2 = svc_ext.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's-ext', 'path': '/mnt/user-data/workspace/ext.txt'},
                )
                self.assertEqual(d_v2['representation']['version_token'], 'sbx:v2:8')
                self.assertEqual(d_v2['inline_text'], 'updated\n')
            finally:
                svc_ext.close()

            # 9. Legacy register_secret without allowed_endpoints MUST NOT raise TypeError
            from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry
            reg = LogicalSecretRegistry()
            reg.register_secret(
                'legacy-sec',
                tenant_id='acme',
                service_identity='svc',
                purpose='sandbox_api',
                auth_mode='bearer',
                secret_value='tok-123',
                allowed_endpoints=None,
            )
            reg.register_secret(
                'storage-sec',
                tenant_id='acme',
                service_identity='s3',
                purpose='storage_object_access',
                auth_mode='s3_sigv4',
                secret_value='ak:sk',
                allowed_endpoints=['https://s3.example.com'],
            )
        finally:
            svc_pol.close()

    def test_async_conversion_worker_cancel_reconciliation_and_pg_sql_helpers(self) -> None:
        from veronica.adapters.preview_postgres_store import (
            PREVIEW_POSTGRES_SCHEMA_STATEMENTS,
            parse_asyncpg_rowcount,
            translate_qmark_sql,
        )

        # 1. PostgreSQL parameter translation ignores `?` inside quoted string literals
        self.assertEqual(
            translate_qmark_sql("SELECT * FROM t WHERE a = ? AND b = 'what?' AND c = 'it''s?' AND d = ?"),
            "SELECT * FROM t WHERE a = $1 AND b = 'what?' AND c = 'it''s?' AND d = $2",
        )
        self.assertEqual(parse_asyncpg_rowcount('UPDATE 3'), 3)
        self.assertEqual(parse_asyncpg_rowcount('INSERT 0 1'), 1)
        self.assertEqual(parse_asyncpg_rowcount('DELETE 0'), 0)
        self.assertGreaterEqual(len(PREVIEW_POSTGRES_SCHEMA_STATEMENTS), 15)

        # 2. Async conversion mode + active worker cancel propagation
        started_ev = threading.Event()
        cancelled_jobs: List[str] = []

        class _SlowCancellableWorker:
            capability_mode = 'isolated_remote'

            def __init__(self) -> None:
                self._events: Dict[str, threading.Event] = {}

            def probe_and_convert(self, **kw: Any) -> dict:
                jid = str(kw['job_id'])
                ev = threading.Event()
                self._events[jid] = ev
                started_ev.set()
                if ev.wait(timeout=3.0):
                    return {'ok': False, 'error': 'conversion-cancelled'}
                return {'ok': True, 'page_count': 1, 'text_pages': ['done'], 'converter_id': 'mock', 'converter_version': '1'}

            def cancel_job(self, *, tenant_id: str, job_id: str) -> bool:
                cancelled_jobs.append(job_id)
                ev = self._events.get(job_id)
                if ev is not None:
                    ev.set()
                    return True
                return False

        slow_w = _SlowCancellableWorker()
        svc_async = PreviewService(
            self.root / 'svc_async',
            conversion_worker=slow_w,
            sandbox_resolver=lambda **kw: {'raw_bytes': b'%PDF-1.4\n%%EOF\n', 'version_token': 'sbx:pdf1:15'},
        )
        try:
            desc = svc_async.resolve_preview(
                tenant_id='acme',
                principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 's-async', 'path': '/mnt/user-data/workspace/a.pdf'},
                async_conversion=True,
            )
            self.assertEqual(desc['job']['state'], 'running')
            jid = desc['job']['job_id']
            self.assertTrue(started_ev.wait(timeout=3.0))
            cancelled = svc_async.cancel_job(tenant_id='acme', principal_id='alice', job_id=jid)
            self.assertEqual(cancelled['state'], 'cancelled')
            self.assertIn(jid, cancelled_jobs)
        finally:
            svc_async.close()

        # 3. Remote worker HTTP Sig v2 POST /internal/v1/jobs/<id>/cancel endpoint
        sec = 'worker-cancel-secret-12345678'
        wsrv = create_preview_worker_server(host='127.0.0.1', port=0, shared_secret=sec)
        wport = wsrv.server_address[1]
        wt = threading.Thread(target=wsrv.serve_forever, daemon=True)
        wt.start()
        try:
            rclient = RemotePreviewWorkerClient(base_url=f'http://127.0.0.1:{wport}', shared_secret=sec)
            # Cancelling a non-running job over Sig v2 returns False cleanly without 401/500
            self.assertFalse(rclient.cancel_job(tenant_id='acme', job_id='pjob_missing_123'))
        finally:
            wsrv.shutdown()
            wsrv.server_close()

        # 4. Governed reconciliation recovers needs_reconciliation -> failed -> retryable commit
        should_fail = {'flag': True}
        files = {'/mnt/user-data/workspace/rec.txt': b'v1\n'}

        def _toggle_writer(**kw: Any) -> dict:
            if should_fail['flag']:
                raise TimeoutError('ambiguous-timeout')
            files[kw['path']] = kw['data']
            return {'version_token': f'sbx:{hashlib.sha256(kw["data"]).hexdigest()[:32]}:{len(kw["data"])}'}

        svc_rec = PreviewService(
            self.root / 'svc_reconcile_gov',
            sandbox_resolver=lambda **kw: {
                'raw_bytes': files[kw['path']],
                'version_token': f'sbx:{hashlib.sha256(files[kw["path"]]).hexdigest()[:32]}:{len(files[kw["path"]])}',
            },
            sandbox_writer=_toggle_writer,
        )
        try:
            d0 = svc_rec.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 's-rec2', 'path': '/mnt/user-data/workspace/rec.txt'},
            )
            with self.assertRaises(TimeoutError):
                svc_rec.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=d0['descriptor_id'],
                    payload={
                        'save_mode': 'in_place_overwrite',
                        'content_utf8': 'v2\n',
                        'expected_version_token': d0['edit_capability']['version_token'],
                        'idempotency_key': 'idem-gov-rec-01',
                    },
                )
            pending = svc_rec.list_pending_reconciliations(tenant_id='acme')
            self.assertEqual(len(pending), 1)
            self.assertEqual(pending[0]['state'], 'needs_reconciliation')
            rec_out = svc_rec.reconcile_edit_idempotency(
                tenant_id='acme',
                target_principal_id='alice',
                idempotency_key='idem-gov-rec-01',
                resolution='mark_failed_retryable',
                actor_principal_id='admin',
                reason='verified-backend-unmodified',
            )
            self.assertEqual(rec_out['state'], 'failed')
            should_fail['flag'] = False
            retry_res = svc_rec.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=d0['descriptor_id'],
                payload={
                    'save_mode': 'in_place_overwrite',
                    'content_utf8': 'v2\n',
                    'expected_version_token': d0['edit_capability']['version_token'],
                    'idempotency_key': 'idem-gov-rec-01',
                },
            )
            self.assertTrue(retry_res['ok'])
            self.assertEqual(files['/mnt/user-data/workspace/rec.txt'], b'v2\n')
        finally:
            svc_rec.close()

    def test_platform_runtime_capability_policy_lookup_never_closes_preview_service(self) -> None:
        from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
        from veronica.tenant_runtime import MultiTenantPlatformRuntime

        with tempfile.TemporaryDirectory() as tmp:
            policy = StaticTenantRbacPolicy({'acme': {'alice': ['tenant_admin', 'agent_operator']}})
            rt = MultiTenantPlatformRuntime(data_dir=Path(tmp), rbac_policy=policy)
            try:
                svc1 = rt.preview_service
                # Trigger capability policy store lookup (called during resolve_preview app_id resolution)
                rt._get_capability_policy_store(create=False)
                self.assertIs(rt.preview_service, svc1)
                # Key store SQLite connection must remain open and usable
                self.assertFalse(svc1.keys.is_erased('acme', 'session:sess-regression'))
                self.assertEqual(svc1.keys.current_generation('acme', 'session:sess-regression'), 1)
            finally:
                rt.close()


if __name__ == '__main__':
    unittest.main()
