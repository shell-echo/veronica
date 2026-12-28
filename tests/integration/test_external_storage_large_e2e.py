"""End-to-end integration tests for Wave 1A: Large-File Latency Optimization + External Cloud Storage (S3/CloudFS).

Exercises:
  - Real local SigV4-verifying S3 HTTP server (explicit test-injected loopback allowance;
    production SafeEgressPolicy remains unchanged).
  - Real POSIX CloudFS mount with dir_fd + O_NOFOLLOW + flock CAS.
  - Real ShellEchoSandboxAdapter single-exec stat/digest/peek + strictly bounded parallel range reader.
  - AEAD-sealed Verified Ingest Cache, Source Epoch Fencing, Borrowed-Object Safety,
    HEAD-vs-GET race rejection, version isolation, single-pass tee, and two-phase async conversion.
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import hmac
import http.server
import io
import json
import os
from pathlib import Path
import shlex
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from urllib import parse as urlparse
import zipfile
import zlib

from veronica.adapters.preview_derived_store import (
    EncryptedChunkedDerivedStore,
    SessionGenerationKeyStore,
)
from veronica.adapters.sandbox_boundary import (
    ShellEchoSandboxAdapter,
    _READ_CHUNK_RAW_BYTES,
)
from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry
from veronica.adapters.storage_backends import (
    CloudFsAdapter,
    ObjectStorageAdapter,
    _sign_s3_v4_headers,
)
from veronica.preview_contract import (
    HARD_MAX_FILE_BYTES,
    PreviewSource,
    SourceSnapshot,
    StreamedSourceHandle,
)
from veronica.preview_http_router import dispatch_preview_http_request
from veronica.preview_service import (
    PreviewForbiddenError,
    PreviewNotFoundError,
    PreviewPreconditionFailedError,
    PreviewService,
    _source_key,
)
from veronica.preview_share_service import PreviewShareService


# ── Helpers for Valid Synthetic Test Payloads ────────────────────────────────

def _make_valid_mp4(total_bytes: int) -> bytes:
    """Build a valid ISO BMFF MP4 header padded cleanly to `total_bytes`."""
    ftyp = struct.pack('>I4s4sI4s', 20, b'ftyp', b'isom', 512, b'isom')
    rem = max(8, total_bytes - len(ftyp))
    mdat_hdr = struct.pack('>I4s', min(rem, 0xFFFFFFFF), b'mdat')
    pad_len = max(0, total_bytes - len(ftyp) - len(mdat_hdr))
    return ftyp + mdat_hdr + (b'\x00\x11\x22\x33' * ((pad_len // 4) + 1))[:pad_len]


def _make_large_csv(target_bytes: int) -> bytes:
    header = b'id,region,amount,status,note\n'
    row_tpl = b'row_%07d,us-east-1,1234.56,active,veronica_large_csv_streaming_payload_line_ok\n'
    chunks = [header]
    total = len(header)
    idx = 0
    block = b''.join(row_tpl % (i,) for i in range(256))
    while total + len(block) < target_bytes:
        chunks.append(block)
        total += len(block)
        idx += 256
    while total < target_bytes:
        line = row_tpl % (idx,)
        chunks.append(line)
        total += len(line)
        idx += 1
    return b''.join(chunks)


def _make_large_log(target_bytes: int) -> bytes:
    line_tpl = b'2026-12-26T12:00:00Z INFO veronica.worker seq=%08d msg=heartbeat_stream_verified_ok\n'
    block = b''.join(line_tpl % (i,) for i in range(256))
    reps = (target_bytes // len(block)) + 1
    return (block * reps)[:target_bytes] + b'2026-12-26T12:59:59Z INFO veronica.tail SENTINEL_EOF_MARKER\n'


def _make_simple_pdf(num_pages: int = 3) -> bytes:
    objs: list[bytes] = []
    kids = ' '.join(f'{3 + i * 2} 0 R' for i in range(num_pages))
    objs.append(b'<< /Type /Catalog /Pages 2 0 R >>')
    objs.append(f'<< /Type /Pages /Kids [{kids}] /Count {num_pages} >>'.encode('ascii'))
    for i in range(num_pages):
        content = f'BT /F1 18 Tf 72 700 Td (Page {i + 1}) Tj ET'.encode('ascii')
        objs.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {4 + i * 2} 0 R >>'.encode('ascii'))
        objs.append(f'<< /Length {len(content)} >>\nstream\n'.encode('ascii') + content + b'\nendstream')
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
    out.extend(f'trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n'.encode('ascii'))
    return bytes(out)


def _make_minimal_docx(extra_pad_bytes: int = 0) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_STORED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'word/document.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p><w:r><w:t>Hello Wave 1A Async DOCX</w:t></w:r></w:p></w:body></w:document>',
        )
        if extra_pad_bytes > 0:
            zf.writestr('word/media/pad.bin', b'\x42' * extra_pad_bytes)
    return buf.getvalue()


# ── Local SigV4-Verifying S3 HTTP Server ─────────────────────────────────────

class _LocalSigV4S3Server:
    """In-process SigV4-verifying S3 server with versioning, CAS, streaming & fault injection."""

    def __init__(self, *, access_key: str = 'AKIA_TEST_KEY', secret_key: str = 'SECRET_TEST_KEY_0123456789', region: str = 'us-east-1') -> None:
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region
        self._lock = threading.Lock()
        # (bucket, key) -> list of versions [{version_id, etag, is_weak, content_type, data, virtual_size, pattern, mode}]
        self.objects: dict[tuple[str, str], list[dict]] = {}
        self.head_count = 0
        self.get_count = 0
        self.put_count = 0
        self.get_body_bytes_sent = 0
        # Fault injection hooks keyed by (bucket, key)
        self.swap_after_head: dict[tuple[str, str], dict] = {}
        self.ignore_get_if_match: set[tuple[str, str]] = set()
        self.short_read_keys: set[tuple[str, str]] = set()
        self.overflow_keys: set[tuple[str, str]] = set()
        self.chunked_unknown_len_keys: set[tuple[str, str]] = set()
        self.omit_get_version_id_keys: set[tuple[str, str]] = set()
        self.head_override_length: dict[tuple[str, str], int] = {}
        self._server = self._build_server()
        self.port = int(self._server.server_address[1])
        self.endpoint_url = f'http://127.0.0.1:{self.port}'
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def reset_counters(self) -> None:
        with self._lock:
            self.head_count = 0
            self.get_count = 0
            self.put_count = 0
            self.get_body_bytes_sent = 0

    def put_object(
        self,
        bucket: str,
        key: str,
        data: bytes = b'',
        *,
        content_type: str = 'application/octet-stream',
        etag: str | None = None,
        is_weak: bool = False,
        version_id: str | None = None,
        virtual_size: int | None = None,
        pattern: bytes = b'VERONICA_66MIB_STREAM_BLOCK_0123',
    ) -> dict:
        with self._lock:
            versions = self.objects.setdefault((bucket, key), [])
            vid = version_id or f'v{len(versions) + 1}'
            if etag is None:
                if virtual_size is not None:
                    etag = hashlib.md5(f'virtual:{bucket}:{key}:{virtual_size}:{vid}'.encode('utf-8')).hexdigest()
                else:
                    etag = hashlib.md5(data).hexdigest()
            rec = {
                'version_id': vid,
                'etag': etag,
                'is_weak': is_weak,
                'content_type': content_type,
                'data': data,
                'virtual_size': virtual_size,
                'pattern': pattern,
            }
            versions.append(rec)
            return rec

    def _get_version(self, bucket: str, key: str, version_id: str | None) -> dict | None:
        with self._lock:
            versions = self.objects.get((bucket, key))
            if not versions:
                return None
            if version_id:
                for v in versions:
                    if v['version_id'] == version_id:
                        return dict(v)
                return None
            return dict(versions[-1])

    def _verify_sigv4(self, handler: http.server.BaseHTTPRequestHandler, body: bytes) -> bool:
        auth = handler.headers.get('Authorization') or ''
        amz_date = handler.headers.get('X-Amz-Date') or ''
        if not auth.startswith('AWS4-HMAC-SHA256 ') or not amz_date:
            return False
        parts = {}
        for item in auth[len('AWS4-HMAC-SHA256 '):].split(','):
            k, _, v = item.strip().partition('=')
            parts[k.strip()] = v.strip()
        cred = parts.get('Credential', '')
        signed_hdrs_str = parts.get('SignedHeaders', '')
        sig = parts.get('Signature', '')
        if not cred.startswith(f'{self.access_key}/') or not signed_hdrs_str or not sig:
            return False

        parsed = urlparse.urlsplit(handler.path)
        canonical_uri = parsed.path or '/'
        q_pairs = urlparse.parse_qsl(parsed.query, keep_blank_values=True)
        q_pairs.sort()
        canonical_query = '&'.join(
            f'{urlparse.quote(k, safe="-_.~")}={urlparse.quote(v, safe="-_.~")}' for k, v in q_pairs
        )
        signed_names = [h.strip().lower() for h in signed_hdrs_str.split(';') if h.strip()]
        hdr_map = {k.lower(): ' '.join(v.strip().split()) for k, v in handler.headers.items()}
        # Recompute using the exact canonical signing helper
        now_dt = datetime.datetime.strptime(amz_date, '%Y%m%dT%H%M%SZ').replace(tzinfo=datetime.timezone.utc)
        reconstructed_headers: dict[str, str] = {}
        for name in signed_names:
            if name in ('host', 'x-amz-date', 'x-amz-content-sha256'):
                continue
            if name not in hdr_map:
                return False
            reconstructed_headers[name] = hdr_map[name]
        expected_hdrs = _sign_s3_v4_headers(
            method=handler.command,
            host=hdr_map.get('host', ''),
            canonical_uri=canonical_uri,
            canonical_query=canonical_query,
            headers=reconstructed_headers,
            payload=body,
            access_key=self.access_key,
            secret_key=self.secret_key,
            region=self.region,
            now_utc=now_dt,
        )
        expected_auth = expected_hdrs['Authorization']
        return hmac.compare_digest(auth, expected_auth)

    def _build_server(self) -> http.server.ThreadingHTTPServer:
        parent = self

        class _Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def log_message(self, format: str, *args) -> None:  # noqa: A002
                return

            def _parse_bucket_key(self) -> tuple[str, str, dict[str, list[str]]]:
                parsed = urlparse.urlsplit(self.path)
                qs = urlparse.parse_qs(parsed.query, keep_blank_values=True)
                raw_path = parsed.path.lstrip('/')
                bucket, _, key = raw_path.partition('/')
                return urlparse.unquote(bucket), urlparse.unquote(key), qs

            def _format_etag(self, rec: dict) -> str:
                return f'W/"{rec["etag"]}"' if rec.get('is_weak') else f'"{rec["etag"]}"'

            def do_HEAD(self) -> None:
                if not parent._verify_sigv4(self, b''):
                    self.send_response(403)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                with parent._lock:
                    parent.head_count += 1
                bucket, key, qs = self._parse_bucket_key()
                vid = (qs.get('versionId') or [None])[0]
                rec = parent._get_version(bucket, key, vid)
                if rec is None:
                    self.send_response(404)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                size = rec['virtual_size'] if rec['virtual_size'] is not None else len(rec['data'])
                self.send_response(200)
                self.send_header('Content-Type', rec['content_type'])
                self.send_header('ETag', self._format_etag(rec))
                self.send_header('x-amz-version-id', rec['version_id'])
                if (bucket, key) in parent.head_override_length:
                    self.send_header('Content-Length', str(parent.head_override_length[(bucket, key)]))
                elif (bucket, key) not in parent.chunked_unknown_len_keys:
                    self.send_header('Content-Length', str(size))
                else:
                    self.send_header('Connection', 'close')
                self.end_headers()
                # Trigger optional HEAD-vs-GET object replacement race right after HEAD completes
                with parent._lock:
                    swap = parent.swap_after_head.pop((bucket, key), None)
                if swap is not None:
                    parent.put_object(bucket, key, **swap)

            def do_GET(self) -> None:
                if not parent._verify_sigv4(self, b''):
                    self.send_response(403)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                bucket, key, qs = self._parse_bucket_key()
                # ListObjectsV2 support for probe/browse
                if not key:
                    with parent._lock:
                        items = [
                            (k, vers[-1])
                            for (b, k), vers in sorted(parent.objects.items())
                            if b == bucket and vers
                        ]
                    xml_parts = ['<?xml version="1.0" encoding="UTF-8"?><ListBucketResult>']
                    for k, v in items:
                        sz = v['virtual_size'] if v['virtual_size'] is not None else len(v['data'])
                        xml_parts.append(f'<Contents><Key>{k}</Key><Size>{sz}</Size><ETag>"{v["etag"]}"</ETag></Contents>')
                    xml_parts.append('</ListBucketResult>')
                    body = ''.join(xml_parts).encode('utf-8')
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/xml')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                with parent._lock:
                    parent.get_count += 1
                vid = (qs.get('versionId') or [None])[0]
                rec = parent._get_version(bucket, key, vid)
                if rec is None:
                    self.send_response(404)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return

                if_match = self.headers.get('If-Match')
                if if_match and (bucket, key) not in parent.ignore_get_if_match:
                    if if_match.strip().strip('"') != rec['etag']:
                        self.send_response(412)
                        self.send_header('Content-Length', '0')
                        self.end_headers()
                        return

                size = rec['virtual_size'] if rec['virtual_size'] is not None else len(rec['data'])
                is_chunked = (bucket, key) in parent.chunked_unknown_len_keys
                is_short = (bucket, key) in parent.short_read_keys
                is_overflow = (bucket, key) in parent.overflow_keys

                self.send_response(200)
                self.send_header('Content-Type', rec['content_type'])
                self.send_header('ETag', self._format_etag(rec))
                if (bucket, key) not in parent.omit_get_version_id_keys:
                    self.send_header('x-amz-version-id', rec['version_id'])
                if is_chunked:
                    self.send_header('Transfer-Encoding', 'chunked')
                    self.send_header('Connection', 'close')
                else:
                    # For overflow test, declare a smaller Content-Length or actual large size
                    self.send_header('Content-Length', str(size))
                    self.send_header('Connection', 'close')
                self.end_headers()

                def _emit_chunk(chunk: bytes) -> None:
                    if is_chunked:
                        self.wfile.write(f'{len(chunk):x}\r\n'.encode('ascii') + chunk + b'\r\n')
                    else:
                        self.wfile.write(chunk)
                    with parent._lock:
                        parent.get_body_bytes_sent += len(chunk)

                if rec['virtual_size'] is not None:
                    pat = rec['pattern']
                    block = (pat * ((262144 // len(pat)) + 1))[:262144]
                    remaining = int(rec['virtual_size'])
                    if is_short:
                        remaining = max(0, remaining - 65536)
                    elif is_overflow:
                        remaining += 1024 * 1024
                    while remaining > 0:
                        n = min(len(block), remaining)
                        _emit_chunk(block[:n])
                        remaining -= n
                else:
                    data = rec['data']
                    if is_short:
                        data = data[: max(0, len(data) // 2)]
                    elif is_overflow:
                        data = data + (b'X' * (512 * 1024))
                    for off in range(0, len(data), 262144):
                        _emit_chunk(data[off:off + 262144])

                if is_chunked:
                    self.wfile.write(b'0\r\n\r\n')
                self.wfile.flush()
                self.close_connection = True

            def do_PUT(self) -> None:
                cl = int(self.headers.get('Content-Length') or '0')
                body = self.rfile.read(cl) if cl > 0 else b''
                if not parent._verify_sigv4(self, body):
                    self.send_response(403)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                with parent._lock:
                    parent.put_count += 1
                bucket, key, _ = self._parse_bucket_key()
                existing = parent._get_version(bucket, key, None)
                if_none_match = (self.headers.get('If-None-Match') or '').strip()
                if_match = (self.headers.get('If-Match') or '').strip()
                if if_none_match == '*' and existing is not None:
                    self.send_response(412)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                if if_match:
                    if existing is None or if_match.strip('"') != existing['etag']:
                        self.send_response(412)
                        self.send_header('Content-Length', '0')
                        self.end_headers()
                        return
                ct = self.headers.get('Content-Type') or 'application/octet-stream'
                rec = parent.put_object(bucket, key, body, content_type=ct)
                self.send_response(200)
                self.send_header('ETag', self._format_etag(rec))
                self.send_header('x-amz-version-id', rec['version_id'])
                self.send_header('Content-Length', '0')
                self.end_headers()

        return http.server.ThreadingHTTPServer(('127.0.0.1', 0), _Handler)


# ── Local Subprocess-Backed Sandbox Adapter for Real Exec Testing ────────────

class _LocalExecSandboxAdapter(ShellEchoSandboxAdapter):
    """Runs ShellEchoSandboxAdapter's real python3 exec scripts against a local temp `/mnt/user-data` mirror."""

    def __init__(self, root_dir: Path) -> None:
        super().__init__('http://127.0.0.1:1', bearer_token='test-token')
        self._mirror = root_dir
        (self._mirror / 'workspace').mkdir(parents=True, exist_ok=True)
        self.exec_calls = 0
        self.stat_digest_calls = 0
        self.range_calls = 0
        self._cnt_lock = threading.Lock()
        self.range_hook = None  # optional callable(offset, length)

    def exec_in_workspace(
        self,
        workspace_id: str,
        command: str,
        *,
        capability: str | None = None,
        cwd: str | None = None,
        timeout_seconds: int | None = None,
        if_match: str | int | None = None,
    ) -> dict:
        with self._cnt_lock:
            self.exec_calls += 1
        # Rewrite /mnt/user-data inside the inline script to our local temp mirror for real OS fd execution
        rewritten = command.replace('/mnt/user-data', str(self._mirror))
        proc = subprocess.run(
            ['/bin/sh', '-c', rewritten.replace('python3 -c', f'{shlex.quote(sys.executable)} -B -c', 1)],
            capture_output=True,
            text=True,
            timeout=timeout_seconds or 30,
        )
        return {
            'result': {
                'exit_code': proc.returncode,
                'stdout': proc.stdout,
                'stderr': proc.stderr,
            }
        }

    def stat_digest_and_peek_workspace_file(self, workspace_id: str, path: str, *, peek_bytes: int = 65536) -> dict:
        with self._cnt_lock:
            self.stat_digest_calls += 1
        return super().stat_digest_and_peek_workspace_file(workspace_id, path, peek_bytes=peek_bytes)

    def read_workspace_file_range(
        self,
        workspace_id: str,
        path: str,
        *,
        offset: int,
        length: int = _READ_CHUNK_RAW_BYTES,
        expected_identity=None,
    ) -> dict:
        with self._cnt_lock:
            self.range_calls += 1
        if callable(self.range_hook):
            self.range_hook(offset, length)
        return super().read_workspace_file_range(
            workspace_id, path, offset=offset, length=length, expected_identity=expected_identity
        )


# ── Main Integration Test Suite ──────────────────────────────────────────────

class ExternalStorageAndLargeFileE2ETests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix='vrn_w1a_e2e_')
        self.root = Path(self._tmp.name)
        self.s3 = _LocalSigV4S3Server()
        self.secrets = LogicalSecretRegistry()
        self.secrets.register_secret(
            'sec-s3-main',
            tenant_id='acme',
            service_identity='conn-s3-main',
            purpose='storage_object_access',
            auth_mode='s3_sigv4',
            secret_value=json.dumps({'access_key': self.s3.access_key, 'secret_key': self.s3.secret_key}),
            allowed_endpoints=(self.s3.endpoint_url,),
        )
        self.cfs_mount = self.root / 'cfs_mount'
        self.cfs_mount.mkdir(parents=True, exist_ok=True)
        self.cfs_adapter = CloudFsAdapter(mount_roots={('acme', 'mnt-cfs-1'): self.cfs_mount})
        # Explicit test-injected loopback allowance (production SafeEgressPolicy defaults remain fail-closed!)
        self.s3_adapter = ObjectStorageAdapter(
            secret_registry=self.secrets,
            allow_loopback_hosts=('127.0.0.1',),
            allow_http_schemes=True,
        )

    def tearDown(self) -> None:
        self.s3.close()
        self._tmp.cleanup()

    def _make_service(self, subdir: str = 'svc', **kwargs) -> PreviewService:
        svc = PreviewService(
            self.root / subdir,
            secret_registry=self.secrets,
            object_storage_adapter=self.s3_adapter,
            cloud_fs_adapter=self.cfs_adapter,
            **kwargs,
        )
        # Raise policy ceiling to 128 MiB + enable external save-as & external share for E2E verification
        svc.put_preview_policy(
            tenant_id='acme',
            principal_id='admin',
            payload={
                'expected_version': 0,
                'reason': 'wave1a-e2e',
                'policy': {
                    'max_file_bytes': 128 * 1024 * 1024,
                    'max_edit_bytes': 4 * 1024 * 1024,
                    'allow_external_save_as': True,
                    'allow_external_share': True,
                    'allow_public_link_share': True,
                    'allow_share_download': True,
                },
            },
        )
        # Register active S3 connection
        c_s3 = svc.governance.create_connection(
            tenant_id='acme',
            actor_principal_id='admin',
            reason='e2e-s3',
            payload={
                'connection_id': 'conn-s3-main',
                'display_name': 'Local SigV4 S3',
                'backend_kind': 'object_storage',
                'provider': 'minio',
                'logical_secret_id': 'sec-s3-main',
                'endpoint_url': self.s3.endpoint_url,
                'region': self.s3.region,
                'allowed_buckets': ['datasets'],
                'allowed_prefixes': [''],
                'path_style': True,
                'supports_conditional_write': True,
                'allowed_operations': ['read', 'overwrite', 'create_copy'],
            },
        )
        probe_s3 = svc.probe_storage_connection(
            tenant_id='acme', principal_id='admin', connection_id='conn-s3-main'
        )
        self.assertTrue(probe_s3['probe']['ok'], f'S3 live probe failed: {probe_s3}')
        svc.governance.transition_connection(
            tenant_id='acme', connection_id='conn-s3-main', target_state='active',
            expected_version=probe_s3['connection']['version'], actor_principal_id='admin', reason='activate',
        )
        # Register active CloudFS connection
        svc.governance.create_connection(
            tenant_id='acme',
            actor_principal_id='admin',
            reason='e2e-cfs',
            payload={
                'connection_id': 'conn-cfs-1',
                'display_name': 'Local POSIX CloudFS',
                'backend_kind': 'cloud_fs',
                'provider': 'nfs',
                'mount_root_id': 'mnt-cfs-1',
                'allowed_subpaths': [''],
                'supports_atomic_replace': True,
                'supports_exclusive_lock': True,
                'allowed_operations': ['read', 'overwrite', 'create_copy'],
            },
        )
        probe_cfs = svc.probe_storage_connection(
            tenant_id='acme', principal_id='admin', connection_id='conn-cfs-1'
        )
        self.assertTrue(probe_cfs['probe']['ok'], f'CloudFS live probe failed: {probe_cfs}')
        svc.governance.transition_connection(
            tenant_id='acme', connection_id='conn-cfs-1', target_state='active',
            expected_version=probe_cfs['connection']['version'], actor_principal_id='admin', reason='activate',
        )
        return svc

    def test_s3_over_64mib_streaming_short_read_overflow_and_unknown_length(self) -> None:
        svc = self._make_service('svc_66m')
        try:
            # 1. >64 MiB (66 MiB) streaming GET over SigV4 S3 without hitting JSON 64 MiB max_response_bytes
            size_66m = 66 * 1024 * 1024
            pat = b'VERONICA_66MIB_STREAM_BLOCK_0123'
            self.s3.put_object(
                'datasets', 'huge/archive66m.log',
                content_type='text/plain',
                virtual_size=size_66m,
                pattern=pat,
            )
            src_66 = {
                'kind': 'object_storage',
                'tenant_id': 'acme',
                'connection_id': 'conn-s3-main',
                'bucket': 'datasets',
                'object_key': 'huge/archive66m.log',
            }
            desc = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src_66)
            self.assertEqual(desc['representation']['byte_length'], size_66m)
            self.assertEqual(desc['render_mode'], 'windowed')
            # Verify tail Range read from chunked store matches deterministic pattern
            stream = svc.open_content_stream(
                tenant_id='acme', principal_id='alice', descriptor_id=desc['descriptor_id'],
                method='GET', range_header=f'bytes={size_66m - 64}-{size_66m - 1}',
            )
            try:
                self.assertEqual(stream.status_code, 206)
                tail = b''.join(stream.chunks or ())
                self.assertEqual(tail, pat * 2)
            finally:
                stream.close()

            # 2. Short-read failure (server drops connection mid-stream)
            self.s3.put_object('datasets', 'faults/short.log', b'A' * (3 * 1024 * 1024), content_type='text/plain')
            self.s3.short_read_keys.add(('datasets', 'faults/short.log'))
            with self.assertRaises(ValueError):
                svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={
                        'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                        'bucket': 'datasets', 'object_key': 'faults/short.log',
                    },
                )

            # 3. Overflow failure (declared size > policy max_file_bytes AND chunked unknown-length > policy limit)
            svc.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={'expected_version': 1, 'reason': 'cap-3m', 'policy': {'max_file_bytes': 3 * 1024 * 1024}},
            )
            self.s3.put_object('datasets', 'faults/big_declared.log', b'B' * (4 * 1024 * 1024), content_type='text/plain')
            with self.assertRaisesRegex(ValueError, 'preview-file-exceeds-policy-limit'):
                svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={
                        'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                        'bucket': 'datasets', 'object_key': 'faults/big_declared.log',
                    },
                )
            self.s3.put_object('datasets', 'faults/chunked_over.log', b'C' * (4 * 1024 * 1024), content_type='text/plain')
            self.s3.chunked_unknown_len_keys.add(('datasets', 'faults/chunked_over.log'))
            with self.assertRaisesRegex(ValueError, 'preview-file-exceeds-policy-limit'):
                svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={
                        'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                        'bucket': 'datasets', 'object_key': 'faults/chunked_over.log',
                    },
                )

            # 4. Unknown-length (`Transfer-Encoding: chunked`) within policy limit succeeds!
            chunked_payload = b'unknown-len-line\n' * (180_000)  # ~3.06 MiB > 2 MiB
            svc.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={'expected_version': 2, 'reason': 'cap-16m', 'policy': {'max_file_bytes': 16 * 1024 * 1024}},
            )
            self.s3.put_object('datasets', 'ok/chunked.log', chunked_payload, content_type='text/plain')
            self.s3.chunked_unknown_len_keys.add(('datasets', 'ok/chunked.log'))
            d_chunk = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={
                    'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                    'bucket': 'datasets', 'object_key': 'ok/chunked.log',
                },
            )
            self.assertEqual(d_chunk['representation']['byte_length'], len(chunked_payload))
            win = svc.get_text_window(
                tenant_id='acme', principal_id='alice', descriptor_id=d_chunk['descriptor_id'], mode='tail', limit=4096,
            )
            self.assertIn('unknown-len-line', win['text'])
        finally:
            svc.close()

    def test_large_10mib_csv_log_mp4_cold_miss_and_warm_verified_cache_hit_zero_transfer(self) -> None:
        sbx_mirror = self.root / 'sbx_mirror'
        sbx = _LocalExecSandboxAdapter(sbx_mirror)

        def _sbx_resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int) -> SourceSnapshot:
            st = sbx.stat_digest_and_peek_workspace_file('vrn-test-ws', path, peek_bytes=65536)
            f_size = int(st['size'])
            f_sha = str(st['sha256'])
            exp_id = {k: int(st[k]) for k in ('dev', 'ino', 'size', 'mtime_ns', 'ctime_ns')}
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename=Path(path).name,
                declared_mime=None,
                byte_length=f_size,
                version_token=f'sbx:{f_sha[:32]}:{f_size}',
                sha256=f_sha,
                raw_bytes=None,
                stream_handle=StreamedSourceHandle(
                    total_bytes=f_size,
                    header_bytes=bytes(st['header_bytes']),
                    stream_factory=lambda: sbx.iter_workspace_file_ranges('vrn-test-ws', path, f_size, exp_id, max_workers=4, max_in_flight=4),
                ),
                supports_in_place_write=(f_size <= 4 * 1024 * 1024),
            )

        svc = self._make_service('svc_10m', sandbox_resolver=_sbx_resolver)
        try:
            csv_10m = _make_large_csv(10_500_000)
            log_10m = _make_large_log(10_500_000)
            mp4_10m = _make_valid_mp4(10_500_000)

            # A. S3 >10 MiB CSV, LOG, MP4: cold miss vs warm hit (0 GETs / 0 body bytes on warm!)
            self.s3.put_object('datasets', 'big/data.csv', csv_10m, content_type='text/csv')
            self.s3.put_object('datasets', 'big/app.log', log_10m, content_type='text/plain')
            self.s3.put_object('datasets', 'big/clip.mp4', mp4_10m, content_type='video/mp4')

            for key, exp_fmt in [('big/data.csv', 'csv'), ('big/app.log', 'text'), ('big/clip.mp4', 'video')]:
                self.s3.reset_counters()
                src = {
                    'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                    'bucket': 'datasets', 'object_key': key,
                }
                t0 = time.perf_counter()
                d_cold = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src)
                cold_ms = (time.perf_counter() - t0) * 1000.0
                self.assertEqual(d_cold['representation']['format'], exp_fmt)
                self.assertEqual(self.s3.head_count, 1)
                self.assertEqual(self.s3.get_count, 1)
                self.assertGreaterEqual(self.s3.get_body_bytes_sent, 10_500_000)

                # Warm hit: MUST perform 1 HEAD, 0 GETs, 0 body bytes transferred!
                self.s3.reset_counters()
                t1 = time.perf_counter()
                d_warm = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src)
                warm_ms = (time.perf_counter() - t1) * 1000.0
                self.assertEqual(d_warm['representation']['format'], exp_fmt)
                self.assertEqual(d_warm['representation']['byte_length'], d_cold['representation']['byte_length'])
                self.assertEqual(self.s3.head_count, 1)
                self.assertEqual(self.s3.get_count, 0)
                self.assertEqual(self.s3.get_body_bytes_sent, 0)
                self.assertLess(warm_ms, cold_ms)

                # Spot-check real viewer endpoints on warm descriptor
                if exp_fmt == 'csv':
                    sh = svc.get_sheet_resource(tenant_id='acme', principal_id='alice', descriptor_id=d_warm['descriptor_id'], sheet_index=0, offset=0, limit=10)
                    self.assertEqual(len(sh['rows']), 10)
                elif exp_fmt == 'text':
                    srch = svc.search_text(tenant_id='acme', principal_id='alice', descriptor_id=d_warm['descriptor_id'], query='SENTINEL_EOF_MARKER', offset=len(log_10m) - 2048)
                    self.assertGreaterEqual(len(srch['matches']), 1)
                elif exp_fmt == 'video':
                    # Verify MP4 tri-state scan remains honest 'unresolved' even on warm hit!
                    _, internal_doc, _ = svc._load_authorized_descriptor(
                        tenant_id='acme', principal_id='alice', descriptor_id=d_warm['descriptor_id'], action='render'
                    )
                    self.assertEqual(internal_doc['_scan_outcome'], 'unresolved')
                    st = svc.open_content_stream(
                        tenant_id='acme', principal_id='alice', descriptor_id=d_warm['descriptor_id'],
                        method='GET', range_header='bytes=0-19',
                    )
                    try:
                        self.assertEqual(st.status_code, 206)
                        self.assertEqual(b''.join(st.chunks or ())[:8], mp4_10m[:8])
                    finally:
                        st.close()

            # B. Weak ETag on S3 MUST NEVER populate or hit Verified Ingest Cache!
            self.s3.put_object('datasets', 'weak/file.log', b'W' * (3 * 1024 * 1024), content_type='text/plain', etag='weak-etag-1', is_weak=True)
            self.s3.reset_counters()
            w_src = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'weak/file.log',
            }
            svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=w_src)
            self.assertEqual(self.s3.get_count, 1)
            svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=w_src)
            self.assertEqual(self.s3.get_count, 2)  # Did NOT cache weak ETag!

            # C. Sandbox >10 MiB cold miss (parallel bounded ranges) + warm hit (0 range RPCs!)
            sbx_file = sbx_mirror / 'workspace' / 'big_metrics.csv'
            sbx_file.write_bytes(csv_10m)
            sbx_src = {'kind': 'sandbox_file', 'session_id': 'sess-10m', 'path': '/mnt/user-data/workspace/big_metrics.csv'}
            t0 = time.perf_counter()
            d_sbx_cold = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=sbx_src)
            sbx_cold_ms = (time.perf_counter() - t0) * 1000.0
            self.assertEqual(sbx.stat_digest_calls, 1)
            self.assertGreater(sbx.range_calls, 60)
            cold_ranges = sbx.range_calls

            t1 = time.perf_counter()
            d_sbx_warm = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=sbx_src)
            sbx_warm_ms = (time.perf_counter() - t1) * 1000.0
            self.assertEqual(sbx.stat_digest_calls, 2)
            self.assertEqual(sbx.range_calls, cold_ranges)  # ZERO range RPCs on warm hit!
            self.assertEqual(d_sbx_warm['representation']['byte_length'], len(csv_10m))
            self.assertLess(sbx_warm_ms, sbx_cold_ms)

            # D. CloudFS >10 MiB cold miss + warm hit (0 chunk re-encryption!)
            cfs_file = self.cfs_mount / 'logs' / 'service.log'
            cfs_file.parent.mkdir(parents=True, exist_ok=True)
            cfs_file.write_bytes(log_10m)
            cfs_src = {'kind': 'cloud_fs', 'tenant_id': 'acme', 'connection_id': 'conn-cfs-1', 'relative_path': 'logs/service.log'}
            d_cfs_cold = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=cfs_src)
            cnt_before = svc.derived._conn.execute('SELECT COUNT(*) FROM chunked_objects').fetchone()[0]
            d_cfs_warm = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=cfs_src)
            cnt_after = svc.derived._conn.execute('SELECT COUNT(*) FROM chunked_objects').fetchone()[0]
            self.assertEqual(cnt_after, cnt_before)  # Borrowed verified chunked object!
            self.assertEqual(d_cfs_warm['representation']['byte_length'], d_cfs_cold['representation']['byte_length'])
        finally:
            svc.close()

    def test_same_metadata_different_content_defeats_stale_cache(self) -> None:
        sbx_mirror = self.root / 'sbx_meta'
        sbx = _LocalExecSandboxAdapter(sbx_mirror)

        def _sbx_resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int) -> SourceSnapshot:
            st = sbx.stat_digest_and_peek_workspace_file('vrn-meta', path, peek_bytes=65536)
            f_size = int(st['size'])
            f_sha = str(st['sha256'])
            exp_id = {k: int(st[k]) for k in ('dev', 'ino', 'size', 'mtime_ns', 'ctime_ns')}
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename=Path(path).name,
                declared_mime=None,
                byte_length=f_size,
                version_token=f'sbx:{f_sha[:32]}:{f_size}',
                sha256=f_sha,
                raw_bytes=None,
                stream_handle=StreamedSourceHandle(
                    total_bytes=f_size,
                    header_bytes=bytes(st['header_bytes']),
                    stream_factory=lambda: sbx.iter_workspace_file_ranges('vrn-meta', path, f_size, exp_id),
                ),
                supports_in_place_write=True,
            )

        svc = self._make_service('svc_meta', sandbox_resolver=_sbx_resolver)
        try:
            # 1. Sandbox file: overwrite with DIFFERENT content of SAME size AND restore EXACT same mtime_ns!
            p = sbx_mirror / 'workspace' / 'same_meta.txt'
            v1 = b'VERSION_ONE_CONTENT_' + (b'A' * (3 * 1024 * 1024))
            v2 = b'VERSION_TWO_CONTENT_' + (b'B' * (3 * 1024 * 1024))
            self.assertEqual(len(v1), len(v2))
            p.write_bytes(v1)
            orig_st = p.stat()
            src = {'kind': 'sandbox_file', 'session_id': 'sess-meta', 'path': '/mnt/user-data/workspace/same_meta.txt'}
            d1 = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src)
            w1 = svc.get_text_window(tenant_id='acme', principal_id='alice', descriptor_id=d1['descriptor_id'], mode='head', limit=1024)
            self.assertTrue(w1['text'].startswith('VERSION_ONE_CONTENT_'))

            # Rewrite in place and clamp mtime back to exact original nanoseconds
            p.write_bytes(v2)
            os.utime(p, ns=(orig_st.st_atime_ns, orig_st.st_mtime_ns))
            d2 = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src)
            w2 = svc.get_text_window(tenant_id='acme', principal_id='alice', descriptor_id=d2['descriptor_id'], mode='head', limit=1024)
            self.assertTrue(w2['text'].startswith('VERSION_TWO_CONTENT_'))
            self.assertNotEqual(d1['representation']['version_token'], d2['representation']['version_token'])

            # 2. CloudFS file: same test
            cp = self.cfs_mount / 'same_meta.log'
            cp.write_bytes(v1)
            c_st = cp.stat()
            c_src = {'kind': 'cloud_fs', 'tenant_id': 'acme', 'connection_id': 'conn-cfs-1', 'relative_path': 'same_meta.log'}
            cd1 = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=c_src)
            cp.write_bytes(v2)
            os.utime(cp, ns=(c_st.st_atime_ns, c_st.st_mtime_ns))
            cd2 = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=c_src)
            cw2 = svc.get_text_window(tenant_id='acme', principal_id='alice', descriptor_id=cd2['descriptor_id'], mode='head', limit=1024)
            self.assertTrue(cw2['text'].startswith('VERSION_TWO_CONTENT_'))
            self.assertNotEqual(cd1['representation']['version_token'], cd2['representation']['version_token'])
        finally:
            svc.close()

    def test_s3_head_vs_get_object_replacement_race_and_version_isolation(self) -> None:
        svc = self._make_service('svc_race')
        try:
            # 1. HEAD-vs-GET race where server honors If-Match -> 412 -> ValueError('source_changed')
            self.s3.put_object('datasets', 'race/strict.txt', b'original-v1\n', content_type='text/plain', version_id='v1')
            self.s3.swap_after_head[('datasets', 'race/strict.txt')] = {
                'data': b'replaced-v2-different\n', 'content_type': 'text/plain', 'version_id': 'v2'
            }
            src_strict = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'race/strict.txt',
            }
            # Note: since versionId=v1 is pinned in GET too, test unversioned swap by clearing versionId on non-versioned key
            self.s3.put_object('datasets', 'race/unver.txt', b'orig-body-1\n', content_type='text/plain', version_id='null')
            self.s3.swap_after_head[('datasets', 'race/unver.txt')] = {
                'data': b'swapped-body-2\n', 'content_type': 'text/plain', 'version_id': 'null'
            }
            src_unver = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'race/unver.txt',
            }
            with self.assertRaisesRegex(ValueError, 'source_changed'):
                svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src_unver)
            # Confirm cache was NOT polluted with wrong bytes
            cnt = svc.derived._conn.execute('SELECT COUNT(*) FROM source_ingest_cache').fetchone()[0]
            self.assertEqual(cnt, 0)

            # 2. HEAD-vs-GET race even when buggy S3 server IGNORES If-Match -> client re-checks ETag/Content-Length and rejects!
            self.s3.put_object('datasets', 'race/buggy.txt', b'good-1\n', content_type='text/plain', version_id='null')
            self.s3.swap_after_head[('datasets', 'race/buggy.txt')] = {
                'data': b'evil-swapped-2\n', 'content_type': 'text/plain', 'version_id': 'null'
            }
            self.s3.ignore_get_if_match.add(('datasets', 'race/buggy.txt'))
            with self.assertRaisesRegex(ValueError, 'source_changed'):
                svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={
                        'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                        'bucket': 'datasets', 'object_key': 'race/buggy.txt',
                    },
                )
            self.assertEqual(svc.derived._conn.execute('SELECT COUNT(*) FROM source_ingest_cache').fetchone()[0], 0)

            # 3. Historical version (v1) vs Latest version (v2) isolation
            self.s3.put_object('datasets', 'docs/report.md', b'# Historical V1\n', content_type='text/markdown', version_id='ver-1')
            self.s3.put_object('datasets', 'docs/report.md', b'# Latest V2\n', content_type='text/markdown', version_id='ver-2')
            src_v1 = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'docs/report.md', 'version_id': 'ver-1',
            }
            src_latest = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'docs/report.md',
            }
            self.assertNotEqual(_source_key(PreviewSource.from_payload(src_v1)), _source_key(PreviewSource.from_payload(src_latest)))
            d_v1 = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src_v1)
            d_lat = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src_latest)
            self.assertIn('Historical V1', d_v1['inline_text'])
            self.assertIn('Latest V2', d_lat['inline_text'])
            # Historical version MUST remain immutable (no in_place_overwrite), latest MUST allow in_place_overwrite!
            self.assertFalse(d_v1['allowed_actions']['edit_in_place'])
            self.assertTrue(d_lat['allowed_actions']['edit_in_place'])
        finally:
            svc.close()

    def test_s3_and_cloudfs_conditional_edit_conflict_save_as_share_revoke_and_erasure(self) -> None:
        svc = self._make_service('svc_edit_share')
        share_svc = PreviewShareService(svc)
        svc.add_session_erasure_listener(
            lambda t, s, r: share_svc.cascade_revoke_for_session(tenant_id=t, session_id=s, reason=r)
        )
        try:
            # 1. S3 conditional If-Match edit + epoch bump + 412 conflict + save_as_copy
            self.s3.put_object('datasets', 'notes/plan.md', b'# Plan v1\n', content_type='text/markdown')
            s3_src = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'notes/plan.md',
            }
            d0 = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=s3_src)
            src_key = _source_key(PreviewSource.from_payload(s3_src))
            epoch0 = svc._get_source_epoch('acme', 'storage:alice:conn-s3-main', src_key)
            self.assertGreaterEqual(epoch0, 1)

            edit_res = svc.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=d0['descriptor_id'],
                payload={
                    'save_mode': 'in_place_overwrite',
                    'content_utf8': '# Plan v2\nUpdated via If-Match.\n',
                    'expected_version_token': d0['representation']['version_token'],
                    'idempotency_key': 'idem-s3-edit-001',
                },
            )
            self.assertTrue(edit_res['ok'])
            epoch1 = svc._get_source_epoch('acme', 'storage:alice:conn-s3-main', src_key)
            self.assertGreater(epoch1, epoch0)
            self.assertIn('Plan v2', edit_res['descriptor']['inline_text'])

            # External concurrent mutation causes 412 conflict on stale version token
            self.s3.put_object('datasets', 'notes/plan.md', b'# Plan v3 external\n', content_type='text/markdown')
            with self.assertRaises(PreviewPreconditionFailedError) as cm:
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=edit_res['descriptor']['descriptor_id'],
                    payload={
                        'save_mode': 'in_place_overwrite',
                        'content_utf8': '# Plan stale overwrite\n',
                        'expected_version_token': edit_res['descriptor']['representation']['version_token'],
                        'idempotency_key': 'idem-s3-edit-conflict-002',
                    },
                )
            self.assertIn(cm.exception.status_code, (409, 412))

            # Save-As Copy to new S3 key (create-only If-None-Match: *) + collision 412
            d_latest = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=s3_src)
            copy_target = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'notes/plan_copy.md',
            }
            cp_res = svc.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=d_latest['descriptor_id'],
                payload={
                    'save_mode': 'save_as_copy',
                    'content_utf8': '# Copied Plan\n',
                    'target_source': copy_target,
                    'idempotency_key': 'idem-s3-copy-003',
                },
                force_save_as=True,
            )
            self.assertTrue(cp_res['ok'])
            with self.assertRaises(PreviewPreconditionFailedError):
                svc.apply_edit(
                    tenant_id='acme', principal_id='alice', descriptor_id=d_latest['descriptor_id'],
                    payload={
                        'save_mode': 'save_as_copy',
                        'content_utf8': '# Colliding Copy\n',
                        'target_source': copy_target,
                        'idempotency_key': 'idem-s3-copy-collide-004',
                    },
                    force_save_as=True,
                )

            # 2. CloudFS conditional edit + 412 conflict + save_as_copy
            cfs_p = self.cfs_mount / 'notes.md'
            cfs_p.write_text('# CFS v1\n', encoding='utf-8')
            cfs_src = {'kind': 'cloud_fs', 'tenant_id': 'acme', 'connection_id': 'conn-cfs-1', 'relative_path': 'notes.md'}
            cd0 = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=cfs_src)
            ce1 = svc.apply_edit(
                tenant_id='acme', principal_id='alice', descriptor_id=cd0['descriptor_id'],
                payload={
                    'save_mode': 'in_place_overwrite',
                    'content_utf8': '# CFS v2\n',
                    'expected_version_token': cd0['representation']['version_token'],
                    'idempotency_key': 'idem-cfs-edit-001',
                },
            )
            self.assertTrue(ce1['ok'])
            self.assertEqual(cfs_p.read_text(encoding='utf-8'), '# CFS v2\n')

            # 3. Large >3 MiB stream_copy share + visitor Range read + revoke + BP03R2 erasure
            big_text = _make_large_log(3 * 1024 * 1024 + 512)
            svc_er = self._make_service(
                'svc_erase',
                sandbox_resolver=lambda **kw: SourceSnapshot(
                    source=PreviewSource(kind='sandbox_file', session_id=kw['session_id'], path=kw['path']),
                    filename=Path(kw['path']).name,
                    declared_mime='text/plain',
                    byte_length=len(big_text),
                    version_token=f'sbx:{hashlib.sha256(big_text).hexdigest()[:32]}:{len(big_text)}',
                    sha256=hashlib.sha256(big_text).hexdigest(),
                    raw_bytes=None,
                    stream_handle=StreamedSourceHandle(
                        total_bytes=len(big_text),
                        header_bytes=big_text[:65536],
                        stream_factory=lambda: (big_text[i:i + 262144] for i in range(0, len(big_text), 262144)),
                    ),
                    supports_in_place_write=True,
                ),
            )
            share_svc_er = PreviewShareService(svc_er)
            svc_er.add_session_erasure_listener(
                lambda t, s, r: share_svc_er.cascade_revoke_for_session(tenant_id=t, session_id=s, reason=r)
            )
            try:
                sbx_share_src = {'kind': 'sandbox_file', 'session_id': 'sess-erase-1', 'path': '/mnt/user-data/workspace/shared_large.log'}
                d_er = svc_er.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=sbx_share_src)
                self.assertEqual(
                    svc_er.derived._conn.execute(
                        "SELECT COUNT(*) FROM source_ingest_cache WHERE scope_id = 'session:sess-erase-1'"
                    ).fetchone()[0],
                    1,
                )
                share_created = share_svc_er.create_share(
                    tenant_id='acme',
                    principal_id='alice',
                    payload={
                        'session_id': 'sess-erase-1',
                        'title': 'Large Sandbox Log Share',
                        'visibility': 'public_link',
                        'allow_download': True,
                        'items': [sbx_share_src],
                    },
                )
                tok = share_created['share_token']
                pub_view = share_svc_er.get_public_share_view(token=tok)
                item_id = pub_view['items'][0]['item_id']
                s_stream = share_svc_er.open_shared_item_stream(
                    token=tok, item_id=item_id, method='GET', range_header='bytes=0-63',
                )
                try:
                    self.assertEqual(s_stream.status_code, 206)
                    self.assertEqual(b''.join(s_stream.chunks or ()), big_text[:64])
                finally:
                    s_stream.close()

                # Revoke share -> immediate anti-enumeration 404 denial
                share_svc_er.revoke_share(
                    tenant_id='acme', share_id=share_created['share_id'], actor_principal_id='alice', is_admin=False, reason='done'
                )
                with self.assertRaises(PreviewNotFoundError):
                    share_svc_er.get_public_share_view(token=tok)

                # BP03R2 session erasure -> destroys keys, purges source_ingest_cache & chunked_objects -> verified_erased!
                er_status = svc_er.erase_session_previews(
                    tenant_id='acme', session_id='sess-erase-1', actor_principal_id='alice', reason='gdpr-delete'
                )
                self.assertTrue(er_status['verified_erased'])
                self.assertEqual(
                    svc_er.derived._conn.execute(
                        "SELECT COUNT(*) FROM source_ingest_cache WHERE scope_id = 'session:sess-erase-1'"
                    ).fetchone()[0],
                    0,
                )
                with self.assertRaises(PreviewForbiddenError):
                    svc_er.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=d_er['descriptor_id'])
            finally:
                svc_er.close()
        finally:
            svc.close()

    def test_concurrent_epoch_bump_generation_erasure_borrowed_object_safety_and_bounded_sandbox_reader(self) -> None:
        # 1. Concurrent epoch bump mid-read prevents stale cache & descriptor publication
        entered_stream = threading.Event()
        release_stream = threading.Event()
        raw_big = b'EPOCH_TEST_' + (b'Z' * (2_200_000))

        def _slow_stream():
            yield raw_big[:65536]
            entered_stream.set()
            release_stream.wait(timeout=5.0)
            yield raw_big[65536:]

        def _slow_sbx_resolver(**kw):
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=kw['session_id'], path=kw['path']),
                filename='race.log',
                declared_mime='text/plain',
                byte_length=len(raw_big),
                version_token=f'sbx:{hashlib.sha256(raw_big).hexdigest()[:32]}:{len(raw_big)}',
                sha256=hashlib.sha256(raw_big).hexdigest(),
                raw_bytes=None,
                stream_handle=StreamedSourceHandle(
                    total_bytes=len(raw_big),
                    header_bytes=raw_big[:65536],
                    stream_factory=_slow_stream,
                ),
            )

        svc_ep = self._make_service('svc_epoch', sandbox_resolver=_slow_sbx_resolver)
        try:
            err_box: list[BaseException] = []

            def _reader():
                try:
                    svc_ep.resolve_preview(
                        tenant_id='acme', principal_id='alice',
                        source_payload={'kind': 'sandbox_file', 'session_id': 'sess-ep', 'path': '/mnt/user-data/workspace/race.log'},
                    )
                except BaseException as exc:
                    err_box.append(exc)

            rt = threading.Thread(target=_reader)
            rt.start()
            self.assertTrue(entered_stream.wait(timeout=3.0))
            # Concurrent write bumps source_epoch while reader is mid-stream!
            svc_ep._invalidate_source_state(
                'acme', 'session:sess-ep', 'sandbox:sess-ep:/mnt/user-data/workspace/race.log',
                new_version_token='sbx:newversion000000000000000000000000:10',
            )
            release_stream.set()
            rt.join(timeout=5.0)
            self.assertEqual(len(err_box), 1)
            self.assertIsInstance(err_box[0], PreviewForbiddenError)
            # Stale cache entry MUST NOT have been published!
            self.assertEqual(
                svc_ep.derived._conn.execute('SELECT COUNT(*) FROM source_ingest_cache').fetchone()[0],
                0,
            )
        finally:
            svc_ep.close()

        # 2. Tampered AEAD source_ingest_cache record fails closed (returns None, re-ingests cleanly)
        #    AND Borrowed-Object Safety (P1-A3): denied caller borrowing cached chunk MUST NOT delete shared chunk!
        deny_bob = {'render': False, 'download': False}

        def _auth_hook(*, tenant_id, principal_id, action, source=None, app_id=None) -> bool:
            if principal_id == 'bob' and action in ('render', 'download') and deny_bob.get(action):
                return False
            return True

        doc_bytes = b'shared-session-doc-bytes-for-borrow-safety\n' * 10
        svc_br = self._make_service(
            'svc_borrow',
            sandbox_resolver=lambda **kw: {'raw_bytes': doc_bytes, 'version_token': f'sbx:{hashlib.sha256(doc_bytes).hexdigest()[:32]}:{len(doc_bytes)}'},
            action_authorizer=_auth_hook,
        )
        try:
            src_b = {'kind': 'sandbox_file', 'session_id': 'sess-shared', 'path': '/mnt/user-data/workspace/shared.txt'}
            d_alice = svc_br.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src_b)

            # Bob has read/probe but neither render nor download -> borrows cached chunk, gets 403, MUST NOT invalidate chunk!
            deny_bob['render'] = True
            deny_bob['download'] = True
            with self.assertRaises(PreviewForbiddenError):
                svc_br.resolve_preview(tenant_id='acme', principal_id='bob', source_payload=src_b)

            # Alice's descriptor & shared chunked object MUST remain completely intact!
            st_alice = svc_br.open_content_stream(
                tenant_id='acme', principal_id='alice', descriptor_id=d_alice['descriptor_id'], method='GET'
            )
            try:
                self.assertEqual(b''.join(st_alice.chunks or ()), doc_bytes)
            finally:
                st_alice.close()

            # Tamper with AEAD payload_sealed in source_ingest_cache -> get_verified_ingest_record returns None!
            row = svc_br.derived._conn.execute('SELECT payload_sealed FROM source_ingest_cache LIMIT 1').fetchone()
            tampered = bytearray(bytes(row['payload_sealed']))
            tampered[-1] ^= 0xFF
            with svc_br.derived._conn:
                svc_br.derived._conn.execute('UPDATE source_ingest_cache SET payload_sealed = ?', (bytes(tampered),))
            gen = svc_br.keys.current_generation('acme', 'session:sess-shared')
            hit = svc_br.derived.get_verified_ingest_record(
                tenant_id='acme', scope_id='session:sess-shared', generation=gen,
                source_key='sandbox:sess-shared:/mnt/user-data/workspace/shared.txt',
                content_key=f'sha256:{hashlib.sha256(doc_bytes).hexdigest()}:len:{len(doc_bytes)}',
                validation_profile='full_inline_v1',
            )
            self.assertIsNone(hit)
        finally:
            svc_br.close()

        # 3. Strictly bounded in-flight sandbox range reader (`max_in_flight <= 4`, ordered output, cancel on error)
        sbx_mirror = self.root / 'sbx_bounded'
        sbx = _LocalExecSandboxAdapter(sbx_mirror)
        big_12 = os.urandom(12 * _READ_CHUNK_RAW_BYTES + 12345)
        f_12 = sbx_mirror / 'workspace' / 'twelve.bin'
        f_12.write_bytes(big_12)
        st = sbx.stat_digest_and_peek_workspace_file('vrn-bnd', '/mnt/user-data/workspace/twelve.bin', peek_bytes=65536)
        self.assertEqual(st['sha256'], hashlib.sha256(big_12).hexdigest())
        exp_id = {k: int(st[k]) for k in ('dev', 'ino', 'size', 'mtime_ns', 'ctime_ns')}

        chunk0_started = threading.Event()
        release_chunk0 = threading.Event()
        seen_offsets: list[int] = []
        active_cnt = 0
        max_active = 0
        hook_lock = threading.Lock()

        def _stall_chunk0(offset: int, _length: int) -> None:
            nonlocal active_cnt, max_active
            with hook_lock:
                seen_offsets.append(offset)
                active_cnt += 1
                if active_cnt > max_active:
                    max_active = active_cnt
            try:
                if offset == 0:
                    chunk0_started.set()
                    release_chunk0.wait(timeout=5.0)
            finally:
                with hook_lock:
                    active_cnt -= 1

        sbx.range_hook = _stall_chunk0
        out_chunks: list[bytes] = []
        reader_err: list[BaseException] = []

        def _consume():
            try:
                for piece in sbx.iter_workspace_file_ranges(
                    'vrn-bnd', '/mnt/user-data/workspace/twelve.bin', len(big_12), exp_id, max_workers=4, max_in_flight=4
                ):
                    out_chunks.append(piece)
            except BaseException as exc:
                reader_err.append(exc)

        ct = threading.Thread(target=_consume)
        ct.start()
        self.assertTrue(chunk0_started.wait(timeout=5.0))
        time.sleep(0.25)  # Give peer workers time to finish chunks 1..3 while chunk 0 stays stalled
        with hook_lock:
            submitted_while_stalled = len(seen_offsets)
            peak_while_stalled = max_active
        # Strictly bounded sliding window: NEVER more than 4 chunks submitted while chunk 0 is stalled!
        self.assertLessEqual(submitted_while_stalled, 4)
        self.assertLessEqual(peak_while_stalled, 4)
        release_chunk0.set()
        ct.join(timeout=15.0)
        self.assertEqual(reader_err, [])
        self.assertEqual(b''.join(out_chunks), big_12)

    def test_hardened_two_phase_async_conversion_and_http_router_202(self) -> None:
        allow_convert = {'ok': True}
        worker_started = threading.Event()
        worker_release = threading.Event()
        pdf_bytes = _make_simple_pdf(4)

        class _FakeStreamWorker:
            capability_mode = 'full_isolated'

            def probe_file(self, **kw):
                worker_started.set()
                worker_release.wait(timeout=5.0)
                return {
                    'ok': True,
                    'page_count': 4,
                    'page_sizes': [{'page': i + 1, 'width_pt': 612, 'height_pt': 792} for i in range(4)],
                    'converter_id': 'fake-pdf-worker',
                    'converter_version': '1',
                    'capability_mode': 'full_isolated',
                }

            def convert_office_to_pdf_file(self, *, src_path, dest_pdf, **kw):
                worker_started.set()
                worker_release.wait(timeout=5.0)
                Path(dest_pdf).write_bytes(pdf_bytes)
                return True, None

            def probe_and_convert(self, **kw):
                worker_started.set()
                worker_release.wait(timeout=5.0)
                return {
                    'ok': True,
                    'page_count': 4,
                    'converter_id': 'fake-inline-worker',
                    'converter_version': '1',
                    'capability_mode': 'full_isolated',
                }

        docx_big = _make_minimal_docx(extra_pad_bytes=2_300_000)
        self.s3.put_object('datasets', 'office/deck.docx', docx_big, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')

        svc = self._make_service(
            'svc_async2p',
            conversion_worker=_FakeStreamWorker(),
            action_authorizer=lambda **kw: allow_convert['ok'] if kw.get('action') == 'convert' else True,
        )

        class _MockRuntime:
            preview_service = svc

            @staticmethod
            def _enforce_tenant_lifecycle(_t: str, *, is_write: bool = False) -> None:
                return

            @staticmethod
            def _effective_tenant_rbac(_t: str):
                return None

        try:
            # Configure raster_worker + fail_closed to verify async response does NOT leak premature fail_closed error!
            svc.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={
                    'expected_version': 1,
                    'reason': 'raster-fail-closed',
                    'policy': {
                        'max_file_bytes': 128 * 1024 * 1024,
                        'office_engine': {
                            'provider': 'raster_worker',
                            'fallback_policy': 'fail_closed',
                        },
                    },
                },
            )
            rt = _MockRuntime()
            docx_src = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'office/deck.docx',
            }

            # 1. Strict boolean validation on `async` -> HTTP 400
            bad_res = dispatch_preview_http_request(
                rt, method='POST', path='/v1/tenants/acme/preview/resolve', headers={},
                raw_body=json.dumps({'source': docx_src, 'async': 'true'}).encode('utf-8'),
                caller_tenant='acme', caller_principal='alice',
            )
            self.assertEqual(bad_res.status_code, 400)

            # 2. Async streamed Office DOCX -> HTTP 202 immediately, NOT premature fail_closed!
            res_202 = dispatch_preview_http_request(
                rt, method='POST', path='/v1/tenants/acme/preview/resolve', headers={},
                raw_body=json.dumps({'source': docx_src, 'async': True}).encode('utf-8'),
                caller_tenant='acme', caller_principal='alice',
            )
            self.assertEqual(res_202.status_code, 202)
            doc_202 = json.loads(res_202.body.decode('utf-8'))
            self.assertIn(doc_202['job']['state'], ('queued', 'running'))
            self.assertTrue(doc_202['allowed_actions']['render'])
            self.assertNotEqual(doc_202.get('degraded_reason'), 'office-raster-worker-unavailable-fail-closed')

            # Release worker and wait for completion
            self.assertTrue(worker_started.wait(timeout=3.0))
            worker_release.set()
            job_id = doc_202['job']['job_id']
            deadline = time.monotonic() + 5.0
            final_state = ''
            while time.monotonic() < deadline:
                j = svc.get_job(tenant_id='acme', principal_id='alice', job_id=job_id)
                final_state = j['state']
                if final_state in ('completed', 'failed', 'revoked'):
                    break
                time.sleep(0.05)
            self.assertEqual(final_state, 'completed')
            refreshed = svc.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=doc_202['descriptor_id'])
            self.assertEqual(refreshed['representation']['page_count'], 4)
            self.assertTrue(refreshed['supports_page_thumbnails'])

            # 3. Phase 2 re-authorization: revoke `convert` permission mid-flight -> job MUST revoke and NOT commit!
            worker_started.clear()
            worker_release.clear()
            docx_big_2 = _make_minimal_docx(extra_pad_bytes=2_310_000)
            self.s3.put_object('datasets', 'office/revoked.docx', docx_big_2, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            rev_src = {
                'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                'bucket': 'datasets', 'object_key': 'office/revoked.docx',
            }
            res_rev = dispatch_preview_http_request(
                rt, method='POST', path='/v1/tenants/acme/preview/resolve', headers={},
                raw_body=json.dumps({'source': rev_src, 'async_conversion': True}).encode('utf-8'),
                caller_tenant='acme', caller_principal='alice',
            )
            self.assertEqual(res_rev.status_code, 202)
            doc_rev = json.loads(res_rev.body.decode('utf-8'))
            self.assertTrue(worker_started.wait(timeout=3.0))
            allow_convert['ok'] = False
            worker_release.set()
            rev_jid = doc_rev['job']['job_id']
            deadline = time.monotonic() + 5.0
            rev_state = ''
            while time.monotonic() < deadline:
                jrec = svc.derived.get_job_record('acme', rev_jid)
                rev_state = jrec['state'] if jrec else ''
                if rev_state in ('completed', 'failed', 'revoked'):
                    break
                time.sleep(0.05)
            self.assertEqual(rev_state, 'revoked')
        finally:
            svc.close()

    def test_p0_atomic_descriptor_insert_erasure_barrier_and_sandbox_fail_closed(self) -> None:
        from veronica.adapters.sandbox_boundary import SandboxBoundaryError

        # ── P0 #1, P1 #4 & P0 #2: Unified single lock, atomic descriptor insert, durable erasure barrier ──
        svc = self._make_service('svc_review_p0')
        try:
            # P0 #1 & P1 #4: PreviewService, SessionGenerationKeyStore, and DerivedStore share ONE single lock!
            self.assertIs(svc.keys._lock, svc._lock)
            self.assertIs(svc.derived._lock, svc._lock)

            # P0 #1: Stale/erased _insert_descriptor_if_current rejects atomically without inserting row
            gen = svc.keys.current_generation('acme', 'session:s_p0')
            seq, epoch = svc._record_source_version_fenced('acme', 'session:s_p0', 'sandbox_file:s_p0:/a.txt', 'v1')
            ok_stale = svc._insert_descriptor_if_current(
                descriptor_id='pdesc_stale_1',
                tenant_id='acme',
                principal_id='alice',
                scope_id='session:s_p0',
                generation=gen,
                source_key='sandbox_file:s_p0:/a.txt',
                version_token='v1',
                expected_seq=seq + 1,  # wrong seq -> MUST reject!
                expected_epoch=epoch,
                chunk_object_id='obj1',
                opaque_etag='"e1"',
                desc_sealed=b'sealed',
                derived_cache_key=None,
                app_id=None,
                policy_ver=1,
                policy_fp='fp',
                conn_version=0,
            )
            self.assertFalse(ok_stale)
            row_check = svc._db.execute('SELECT 1 FROM preview_descriptors WHERE descriptor_id = ?', ('pdesc_stale_1',)).fetchone()
            self.assertIsNone(row_check)

            # P0 #2: Active plaintext temp dir blocks verified_erased until task exits & temp dir is purged!
            task_entered = threading.Event()
            release_task = threading.Event()
            saw_cancel = {'cancelled': False}
            temp_dir_holder: dict[str, Path] = {}

            def _long_plaintext_task() -> None:
                with svc._track_plaintext_work(
                    tenant_id='acme', scope_id='session:s_p0', generation=gen, kind='test_worker', job_id='j_p0'
                ) as wctx:
                    td = Path(tempfile.mkdtemp(prefix='veronica_p0_test_'))
                    (td / 'secret.txt').write_bytes(b'TOP_SECRET_PLAINTEXT')
                    wctx['register_temp_dir'](td)
                    temp_dir_holder['path'] = td
                    task_entered.set()
                    # Wait longer than the erasure barrier's short wait_timeout
                    release_task.wait(timeout=10.0)
                    saw_cancel['cancelled'] = wctx['cancel_event'].is_set()
                    wctx['cleanup_temp_dir'](td)

            t = threading.Thread(target=_long_plaintext_task)
            t.start()
            self.assertTrue(task_entered.wait(timeout=3.0))

            # Run erasure while task + plaintext file are still active -> MUST NOT report verified_erased!
            ev = svc.erase_session_previews(
                tenant_id='acme', session_id='s_p0', actor_principal_id='admin', reason='p0-barrier-test'
            )
            self.assertEqual(ev['state'], 'cleanup_pending')
            self.assertFalse(ev['verified_erased'])
            self.assertTrue(ev['cleanup_pending'])

            # Release worker so it sees cancellation and cleans up temp dir, then retry pending cleanups
            release_task.set()
            t.join(timeout=5.0)
            self.assertTrue(saw_cancel['cancelled'])
            self.assertFalse(temp_dir_holder['path'].exists())

            svc.keys.retry_pending_cleanups()
            after_status = svc.get_session_erasure_status(tenant_id='acme', session_id='s_p0')
            self.assertTrue(after_status['verified_erased'])
            self.assertFalse(after_status['cleanup_pending'])

            # P0 #2 (durable across restart): persist a plaintext temp dir in svc, restart into fresh svc2,
            # verify erase_session_previews blocks verified_erased while dir cannot be removed, then cleans up!
            gen_r = svc.keys.current_generation('acme', 'session:s_p0_restart')
            surviving_td = Path(tempfile.mkdtemp(prefix='veronica_p0_restart_'))
            (surviving_td / 'leak.txt').write_bytes(b'CRASH_SURVIVING_PLAINTEXT')
            svc._persist_pending_plaintext_path('acme', 'session:s_p0_restart', gen_r, surviving_td)
        finally:
            svc.close()

        svc2 = PreviewService(
            self.root / 'svc_review_p0',
            secret_registry=self.secrets,
            object_storage_adapter=self.s3_adapter,
            cloud_fs_adapter=self.cfs_adapter,
        )
        try:
            import shutil as _shutil
            orig_rmtree = _shutil.rmtree
            block_delete = {'active': True}

            def _flaky_rmtree(p, *args, **kwargs):
                if block_delete['active'] and Path(p) == surviving_td:
                    raise PermissionError('simulated-busy-plaintext-dir')
                return orig_rmtree(p, *args, **kwargs)

            _shutil.rmtree = _flaky_rmtree  # type: ignore[assignment]
            try:
                ev_r = svc2.erase_session_previews(
                    tenant_id='acme', session_id='s_p0_restart', actor_principal_id='admin', reason='p0-restart-test'
                )
                self.assertEqual(ev_r['state'], 'cleanup_pending')
                self.assertFalse(ev_r['verified_erased'])
                self.assertTrue(surviving_td.exists())
            finally:
                block_delete['active'] = False
                _shutil.rmtree = orig_rmtree  # type: ignore[assignment]

            svc2.keys.retry_pending_cleanups()
            st_r = svc2.get_session_erasure_status(tenant_id='acme', session_id='s_p0_restart')
            self.assertTrue(st_r['verified_erased'])
            self.assertFalse(st_r['cleanup_pending'])
            self.assertFalse(surviving_td.exists())
        finally:
            svc2.close()

        # ── P0 #3: tenant_runtime._resolve_sandbox MUST NEVER fall back on SandboxBoundaryError ──
        sbx_dir = self.root / 'p0_sbx_hardlink'
        sbx = _LocalExecSandboxAdapter(sbx_dir)
        target_file = sbx_dir / 'real.txt'
        target_file.write_bytes(b'secret')
        hardlink = sbx_dir / 'link.txt'
        os.link(target_file, hardlink)

        # Direct boundary check proves st_nlink > 1 raises SandboxBoundaryError
        with self.assertRaises(SandboxBoundaryError):
            sbx.stat_digest_and_peek_workspace_file('ws-p0', '/mnt/user-data/workspace/link.txt')

        # Also verify runtime_composition / tenant_runtime source code does NOT swallow SandboxBoundaryError into read_session_sandbox_file
        src_dir = Path(__file__).resolve().parents[2] / 'src' / 'veronica'
        combined_text = '\n'.join(
            (src_dir / fname).read_text(encoding='utf-8')
            for fname in ('tenant_runtime.py', 'runtime_composition.py')
        )
        idx = combined_text.index('def _resolve_sandbox(')
        snippet = combined_text[idx:idx + 6000]
        self.assertNotIn('except SandboxBoundaryError', snippet)

    def test_p1_cas_epoch_tamper_borrowed_ownership_and_s3_header_pinning(self) -> None:
        # ── P1 #5 (seq CAS), P1 #6 (borrowed ownership surrender), P1 #7 (AEAD epoch tamper) ──
        svc = self._make_service('svc_review_p1_a')
        try:
            gen = svc.keys.current_generation('acme', 'session:s_p1')
            src_key = 'sandbox_file:s_p1:/doc.txt'

            # P1 #5: Reader A captures (start_epoch=0, start_seq=0); Reader B finishes first with v2 (seq=1);
            # Reader A then tries to record older v1 with expected_start_seq=0 -> MUST fail closed with CAS conflict!
            start_epoch, start_seq = svc._get_source_epoch_and_seq('acme', 'session:s_p1', src_key)
            self.assertEqual((start_epoch, start_seq), (0, 0))
            seq_b, ep_b = svc._record_source_version_fenced(
                'acme', 'session:s_p1', src_key, 'v2',
                expected_start_epoch=start_epoch, expected_start_seq=start_seq, generation=gen,
            )
            self.assertEqual((seq_b, ep_b), (1, 1))
            with self.assertRaisesRegex(PreviewForbiddenError, 'preview-stale-read-cas-conflict'):
                svc._record_source_version_fenced(
                    'acme', 'session:s_p1', src_key, 'v1',
                    expected_start_epoch=start_epoch, expected_start_seq=start_seq, generation=gen,
                )

            # P1 #7: Tampering SQL source_ingest_cache.source_epoch must fail closed on unseal verification!
            payload_bytes = b'hello-epoch-bound-ingest\n' * 100
            cinfo = svc.derived.put_chunked_object(
                tenant_id='acme', scope_id='session:s_p1', generation=gen,
                object_key=src_key, data=payload_bytes, metadata={'format': 'text'},
            )
            ok_put = svc.derived.put_verified_ingest_record(
                tenant_id='acme', scope_id='session:s_p1', generation=gen,
                source_key=src_key, content_key='ck_p1_7', validation_profile='full_inline_v1',
                object_id=cinfo['object_id'], total_bytes=cinfo['total_bytes'],
                total_sha256=cinfo['total_sha256'], source_epoch=1,
                payload={'format': 'text', 'mime_type': 'text/plain', 'is_text': True, 'safe_for_preview': True,
                         'scan_outcome': 'passed', 'scan_reason': 'inspected', 'truncated': False},
            )
            self.assertTrue(ok_put)
            # Untampered read succeeds for expected_source_epoch=1
            rec_ok = svc.derived.get_verified_ingest_record(
                tenant_id='acme', scope_id='session:s_p1', generation=gen,
                source_key=src_key, content_key='ck_p1_7', validation_profile='full_inline_v1',
                expected_source_epoch=1,
            )
            self.assertIsNotNone(rec_ok)
            # Tamper SQL column source_epoch from 1 -> 2 (AEAD plaintext still has source_epoch=1)
            with svc.derived._lock:
                with svc.derived._conn:
                    svc.derived._conn.execute(
                        'UPDATE source_ingest_cache SET source_epoch = 2 WHERE source_key = ? AND content_key = ?',
                        (src_key, 'ck_p1_7'),
                    )
            rec_tampered = svc.derived.get_verified_ingest_record(
                tenant_id='acme', scope_id='session:s_p1', generation=gen,
                source_key=src_key, content_key='ck_p1_7', validation_profile='full_inline_v1',
                expected_source_epoch=2,
            )
            self.assertIsNone(rec_tampered)

            # P1 #6: After publishing into source_ingest_cache, a subsequent failure before descriptor publish
            # MUST NOT invalidate the shared chunk object!
            self.s3.put_object('datasets', 'p1_6/shared.txt', b'shared-content-p1-6\n' * 64, content_type='text/plain')
            orig_insert = svc._insert_descriptor_if_current
            fail_once = {'armed': True}

            def _fail_first_insert(**kw):
                if fail_once['armed']:
                    fail_once['armed'] = False
                    return False
                return orig_insert(**kw)

            svc._insert_descriptor_if_current = _fail_first_insert  # type: ignore[method-assign]
            try:
                with self.assertRaisesRegex(PreviewForbiddenError, 'preview-stale-or-erased-before-publish'):
                    svc.resolve_preview(
                        tenant_id='acme', principal_id='alice',
                        source_payload={
                            'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                            'bucket': 'datasets', 'object_key': 'p1_6/shared.txt',
                        },
                    )
            finally:
                svc._insert_descriptor_if_current = orig_insert  # type: ignore[method-assign]

            # Warm second call MUST still hit the intact shared chunk object (0 S3 GETs!)
            self.s3.reset_counters()
            d_warm = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={
                    'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                    'bucket': 'datasets', 'object_key': 'p1_6/shared.txt',
                },
            )
            self.assertEqual(self.s3.get_count, 0)
            self.assertIn('shared-content-p1-6', d_warm['inline_text'])

            # P1 #8a: S3 GET omitting x-amz-version-id when version was pinned/requested MUST fail closed (`source_changed`)!
            rec_v = self.s3.put_object('datasets', 'p1_8/omit_vid.txt', b'versioned-body', content_type='text/plain')
            self.s3.omit_get_version_id_keys.add(('datasets', 'p1_8/omit_vid.txt'))
            with self.assertRaisesRegex(ValueError, 'source_changed'):
                svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={
                        'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                        'bucket': 'datasets', 'object_key': 'p1_8/omit_vid.txt', 'version_id': rec_v['version_id'],
                    },
                )

            # P1 #8b: Chunked GET whose streamed length != pinned HEAD Content-Length MUST fail closed (`source_changed`)!
            chunked_mismatch = b'M' * (2_400_000)
            self.s3.put_object('datasets', 'p1_8/len_mismatch.log', chunked_mismatch, content_type='text/plain')
            self.s3.chunked_unknown_len_keys.add(('datasets', 'p1_8/len_mismatch.log'))
            self.s3.head_override_length[('datasets', 'p1_8/len_mismatch.log')] = len(chunked_mismatch) + 4096
            with self.assertRaisesRegex(ValueError, 'source_changed'):
                svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={
                        'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                        'bucket': 'datasets', 'object_key': 'p1_8/len_mismatch.log',
                    },
                )
        finally:
            svc.close()

    def test_p1_async_reauth_atomic_commit_fail_closed_edit_gate_and_pool_quota(self) -> None:
        pdf_bytes = _make_simple_pdf(2)
        allow_convert = {'ok': True}
        conv_done = threading.Event()
        release_after_conv = threading.Event()
        probe2_called = {'count': 0}
        fail_worker = {'fail': False}
        block_worker = threading.Event()
        worker_entered = threading.Event()

        class _StepWorker:
            capability_mode = 'full_isolated'

            def convert_office_to_pdf_file(self, *, src_path, dest_pdf, **kw):
                worker_entered.set()
                if block_worker.is_set():
                    release_after_conv.wait(timeout=5.0)
                if fail_worker['fail']:
                    return False, 'simulated-office-worker-failure'
                Path(dest_pdf).write_bytes(pdf_bytes)
                conv_done.set()
                release_after_conv.wait(timeout=5.0)
                return True, None

            def probe_file(self, **kw):
                probe2_called['count'] += 1
                return {
                    'ok': True, 'page_count': 2,
                    'page_sizes': [{'page': 1, 'width_pt': 612, 'height_pt': 792}, {'page': 2, 'width_pt': 612, 'height_pt': 792}],
                    'converter_id': 'step-worker', 'converter_version': '1', 'capability_mode': 'full_isolated',
                }

            def probe_and_convert(self, **kw):
                worker_entered.set()
                if block_worker.is_set():
                    release_after_conv.wait(timeout=5.0)
                if fail_worker['fail']:
                    return {'ok': False, 'error': 'simulated-inline-failure'}
                return {
                    'ok': True, 'page_count': 2,
                    'converter_id': 'step-inline', 'converter_version': '1', 'capability_mode': 'full_isolated',
                }

        svc = self._make_service(
            'svc_review_p1_b',
            conversion_worker=_StepWorker(),
            action_authorizer=lambda **kw: allow_convert['ok'] if kw.get('action') == 'convert' else True,
        )
        # Tighten bounded async quota for P1 #12 test
        svc._async_job_sem = threading.BoundedSemaphore(1)

        class _MockRuntime:
            preview_service = svc

            @staticmethod
            def _enforce_tenant_lifecycle(_t: str, *, is_write: bool = False) -> None:
                return

            @staticmethod
            def _effective_tenant_rbac(_t: str):
                return None

        try:
            svc.put_preview_policy(
                tenant_id='acme', principal_id='admin',
                payload={
                    'expected_version': 1,
                    'reason': 'p1-office-fc',
                    'policy': {
                        'max_file_bytes': 64 * 1024 * 1024,
                        'formats': {
                            'docx': {'allow_preview': True, 'allow_edit': True, 'allow_download': True},
                        },
                        'office_engine': {'provider': 'raster_worker', 'fallback_policy': 'fail_closed'},
                    },
                },
            )

            # ── P1 #9 & P1 #11 (pending edit gate) & P1 #12 (quota 429) ──
            docx1 = _make_minimal_docx(extra_pad_bytes=2_320_000)
            self.s3.put_object('datasets', 'p1_9/doc1.docx', docx1, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            self.s3.put_object('datasets', 'p1_9/doc2.docx', _make_minimal_docx(extra_pad_bytes=2_330_000), content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')

            d1 = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={
                    'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                    'bucket': 'datasets', 'object_key': 'p1_9/doc1.docx',
                },
                async_conversion=True,
            )
            # P1 #11: Pending fail_closed Office descriptor MUST NOT grant edit capabilities!
            self.assertIsNone(d1.get('office_patch'))
            self.assertEqual(d1['edit_capability']['edit_mode'], 'none')
            self.assertFalse(d1['allowed_actions']['edit_in_place'])
            with self.assertRaisesRegex(PreviewForbiddenError, 'office-fail-closed-edit-blocked'):
                svc.get_office_edit_model(tenant_id='acme', principal_id='alice', descriptor_id=d1['descriptor_id'])

            self.assertTrue(conv_done.wait(timeout=3.0))

            # P1 #12: With quota=1 saturated, a second async request MUST return HTTP 429 cleanly!
            res_429 = dispatch_preview_http_request(
                _MockRuntime(), method='POST', path='/v1/tenants/acme/preview/resolve', headers={},
                raw_body=json.dumps({
                    'source': {
                        'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                        'bucket': 'datasets', 'object_key': 'p1_9/doc2.docx',
                    },
                    'async': True,
                }).encode('utf-8'),
                caller_tenant='acme', caller_principal='alice',
            )
            self.assertEqual(res_429.status_code, 429)

            # P1 #9: Revoke `convert` AFTER Office->PDF conversion and BEFORE second `probe_file` dispatch!
            allow_convert['ok'] = False
            release_after_conv.set()
            jid1 = d1['job']['job_id']
            deadline = time.monotonic() + 5.0
            st1 = ''
            while time.monotonic() < deadline:
                jr = svc.derived.get_job_record('acme', jid1)
                st1 = jr['state'] if jr else ''
                if st1 in ('completed', 'failed', 'revoked'):
                    break
                time.sleep(0.03)
            self.assertEqual(st1, 'revoked')
            self.assertEqual(probe2_called['count'], 0)

            # ── P1 #11 (on failure, revoke ALL render & edit capabilities on descriptor) ──
            allow_convert['ok'] = True
            fail_worker['fail'] = True
            block_worker.clear()
            release_after_conv.set()
            docx_fail = _make_minimal_docx(extra_pad_bytes=2_340_000)
            self.s3.put_object('datasets', 'p1_11/fail.docx', docx_fail, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            d_fail = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={
                    'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                    'bucket': 'datasets', 'object_key': 'p1_11/fail.docx',
                },
                async_conversion=True,
            )
            jid_f = d_fail['job']['job_id']
            deadline = time.monotonic() + 5.0
            st_f = ''
            while time.monotonic() < deadline:
                jr = svc.derived.get_job_record('acme', jid_f)
                st_f = jr['state'] if jr else ''
                if st_f in ('completed', 'failed', 'revoked'):
                    break
                time.sleep(0.03)
            self.assertEqual(st_f, 'failed')
            d_fail_after = svc.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=d_fail['descriptor_id'])
            self.assertFalse(d_fail_after['allowed_actions']['render'])
            self.assertFalse(d_fail_after['allowed_actions']['edit_in_place'])
            self.assertIsNone(d_fail_after.get('office_patch'))
            with self.assertRaisesRegex(PreviewForbiddenError, 'office-fail-closed-edit-blocked'):
                svc.get_office_edit_model(tenant_id='acme', principal_id='alice', descriptor_id=d_fail['descriptor_id'])

            # ── P1 #10: Descriptor invalidated right before async commit MUST NOT mark job `completed`! ──
            fail_worker['fail'] = False
            conv_done.clear()
            release_after_conv.clear()
            block_worker.set()
            worker_entered.clear()
            docx_inv = _make_minimal_docx(extra_pad_bytes=2_350_000)
            self.s3.put_object('datasets', 'p1_10/inv.docx', docx_inv, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            d_inv = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={
                    'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                    'bucket': 'datasets', 'object_key': 'p1_10/inv.docx',
                },
                async_conversion=True,
            )
            self.assertTrue(worker_entered.wait(timeout=3.0))
            # Invalidate descriptor row directly while worker is running
            with svc._lock:
                with svc._db:
                    svc._db.execute(
                        'UPDATE preview_descriptors SET invalidated = 1 WHERE descriptor_id = ?',
                        (d_inv['descriptor_id'],),
                    )
            release_after_conv.set()
            jid_inv = d_inv['job']['job_id']
            deadline = time.monotonic() + 5.0
            st_inv = ''
            while time.monotonic() < deadline:
                jr = svc.derived.get_job_record('acme', jid_inv)
                st_inv = jr['state'] if jr else ''
                if st_inv in ('completed', 'failed', 'revoked'):
                    break
                time.sleep(0.03)
            self.assertEqual(st_inv, 'revoked')

            # ── P1 #10b: Exact SQLite derived_cache trigger failure -> BOTH job AND descriptor MUST report `failed`! ──
            block_worker.clear()
            conv_done.clear()
            release_after_conv.set()
            with svc.derived._lock:
                with svc.derived._conn:
                    svc.derived._conn.execute(
                        "CREATE TRIGGER fail_cache BEFORE INSERT ON derived_cache BEGIN SELECT RAISE(ABORT, 'test'); END"
                    )
            try:
                docx_trig = _make_minimal_docx(extra_pad_bytes=2_360_000)
                self.s3.put_object('datasets', 'p1_10/trig.docx', docx_trig, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
                d_trig = svc.resolve_preview(
                    tenant_id='acme', principal_id='alice',
                    source_payload={
                        'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                        'bucket': 'datasets', 'object_key': 'p1_10/trig.docx',
                    },
                    async_conversion=True,
                )
                jid_t = d_trig['job']['job_id']
                deadline = time.monotonic() + 5.0
                st_t = ''
                while time.monotonic() < deadline:
                    jr = svc.derived.get_job_record('acme', jid_t)
                    st_t = jr['state'] if jr else ''
                    if st_t in ('completed', 'failed', 'revoked'):
                        break
                    time.sleep(0.03)
                self.assertEqual(st_t, 'failed')
                d_trig_after = svc.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=d_trig['descriptor_id'])
                self.assertEqual(d_trig_after['job']['state'], 'failed')
                self.assertFalse(d_trig_after['allowed_actions']['render'])
                self.assertIsNone(d_trig_after.get('office_patch'))
            finally:
                with svc.derived._lock:
                    with svc.derived._conn:
                        svc.derived._conn.execute('DROP TRIGGER IF EXISTS fail_cache')

            # ── P1 #11b: Editable fail_closed DOCX restores deferred `office_patch` & `edit_capability` on `completed`! ──
            fail_worker['fail'] = False
            block_worker.set()
            conv_done.clear()
            release_after_conv.clear()
            worker_entered.clear()
            docx_ok = _make_minimal_docx(extra_pad_bytes=2_370_000)
            self.s3.put_object('datasets', 'p1_11/editable_ok.docx', docx_ok, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            d_ok = svc.resolve_preview(
                tenant_id='acme', principal_id='alice',
                source_payload={
                    'kind': 'object_storage', 'tenant_id': 'acme', 'connection_id': 'conn-s3-main',
                    'bucket': 'datasets', 'object_key': 'p1_11/editable_ok.docx',
                },
                async_conversion=True,
            )
            # While running: strictly withheld
            self.assertIsNone(d_ok.get('office_patch'))
            self.assertEqual(d_ok['edit_capability']['readonly_reason'], 'office-async-conversion-pending')
            with self.assertRaisesRegex(PreviewForbiddenError, 'office-fail-closed-edit-blocked'):
                svc.get_office_edit_model(tenant_id='acme', principal_id='alice', descriptor_id=d_ok['descriptor_id'])

            self.assertTrue(worker_entered.wait(timeout=3.0))
            release_after_conv.set()
            jid_ok = d_ok['job']['job_id']
            deadline = time.monotonic() + 5.0
            st_ok = ''
            while time.monotonic() < deadline:
                jr = svc.derived.get_job_record('acme', jid_ok)
                st_ok = jr['state'] if jr else ''
                if st_ok in ('completed', 'failed', 'revoked'):
                    break
                time.sleep(0.03)
            self.assertEqual(st_ok, 'completed')
            # Directly calling get_descriptor (NO second resolve_preview) MUST expose restored office_patch & allow edit model!
            d_ok_after = svc.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=d_ok['descriptor_id'])
            self.assertEqual(d_ok_after['job']['state'], 'completed')
            self.assertIsNotNone(d_ok_after.get('office_patch'))
            self.assertIn('in_place_overwrite', d_ok_after['office_patch']['save_modes'])
            self.assertNotEqual(d_ok_after['edit_capability'].get('readonly_reason'), 'office-async-conversion-pending')
            model = svc.get_office_edit_model(tenant_id='acme', principal_id='alice', descriptor_id=d_ok['descriptor_id'])
            self.assertEqual(model['descriptor_id'], d_ok['descriptor_id'])
        finally:
            release_after_conv.set()
            svc.close()


if __name__ == '__main__':
    unittest.main()
