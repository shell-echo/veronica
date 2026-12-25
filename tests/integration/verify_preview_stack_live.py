"""Live containerized end-to-end verification for the Dedicated Preview Service.

Exercises real external infrastructure when environment variables are supplied:
  - `VERONICA_POSTGRES_DSN`: Real PostgreSQL 16/18 database via Apache-2.0 `asyncpg`
  - `VERONICA_PREVIEW_REQUIRE_SHARED_PG=1` & `VERONICA_PREVIEW_USE_AESGCM=1`
  - Two distinct `PreviewService` replicas sharing one PostgreSQL DB + shared encrypted chunk dir
  - Optional `VERONICA_TEST_S3_ENDPOINT` / `VERONICA_TEST_S3_ACCESS_KEY` / `VERONICA_TEST_S3_SECRET_KEY` / `VERONICA_TEST_S3_BUCKET` (MinIO)
  - Optional `VERONICA_PREVIEW_WORKER_URL` / `VERONICA_PREVIEW_WORKER_SECRET` (real Boundary-3 LibreOffice/Poppler/FFmpeg container)
"""

from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from urllib import request as urlrequest
import zipfile

from veronica.adapters.storage_backends import ObjectStorageAdapter
from veronica.preview_service import (
    PreviewForbiddenError,
    PreviewPreconditionFailedError,
    PreviewService,
)


def _build_minimal_docx(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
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
            f'<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>',
        )
    return buf.getvalue()


def _build_minimal_pdf(text: str) -> bytes:
    stream = f'BT /F1 18 Tf 72 720 Td ({text}) Tj ET\n'.encode('ascii')
    objs = [
        b'1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n',
        b'2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n',
        b'3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n',
        b'4 0 obj << /Length ' + str(len(stream)).encode('ascii') + b' >> stream\n' + stream + b'endstream endobj\n',
        b'5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n',
    ]
    out = bytearray(b'%PDF-1.4\n')
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f'xref\n0 {len(objs) + 1}\n0000000000 65535 f \n'.encode('ascii'))
    for off in offsets[1:]:
        out.extend(f'{off:010d} 00000 n \n'.encode('ascii'))
    out.extend(f'trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n'.encode('ascii'))
    return bytes(out)


def main() -> int:
    dsn = os.environ.get('VERONICA_POSTGRES_DSN', '').strip()
    if not dsn:
        print('ERROR: VERONICA_POSTGRES_DSN is required', file=sys.stderr)
        return 2

    os.environ['VERONICA_PREVIEW_REQUIRE_SHARED_PG'] = '1'
    os.environ['VERONICA_PREVIEW_USE_AESGCM'] = '1'

    shared_dir = Path(os.environ.get('VERONICA_SHARED_PREVIEW_DIR', tempfile.mkdtemp(prefix='vrn-pg-e2e-')))
    shared_dir.mkdir(parents=True, exist_ok=True)

    sandbox_files = {
        '/mnt/user-data/workspace/multi.md': b'# Multi-Replica PG + AES-GCM\n' + (b'0123456789abcdef' * 4000),
        '/mnt/user-data/workspace/sample.pdf': _build_minimal_pdf('Veronica Live PDF'),
        '/mnt/user-data/workspace/sample.docx': _build_minimal_docx('Veronica Live DOCX'),
    }

    def _sbx_res(**kw):
        raw = sandbox_files[kw['path']]
        return {'raw_bytes': raw, 'version_token': f'sbx:{hashlib.sha256(raw).hexdigest()[:32]}:{len(raw)}'}

    def _sbx_wr(**kw):
        sandbox_files[kw['path']] = kw['data']
        raw = kw['data']
        return {'version_token': f'sbx:{hashlib.sha256(raw).hexdigest()[:32]}:{len(raw)}'}

    tenant = f'livepg-{int(time.time())}'
    obj_adapter_a = ObjectStorageAdapter()
    obj_adapter_b = ObjectStorageAdapter()

    replica_a = PreviewService(
        shared_dir,
        postgres_dsn=dsn,
        object_storage_adapter=obj_adapter_a,
        chunk_size=16384,
        stream_recheck_interval_seconds=0.05,
        stream_recheck_byte_threshold=16384,
        sandbox_resolver=_sbx_res,
        sandbox_writer=_sbx_wr,
    )
    replica_b = PreviewService(
        shared_dir,
        postgres_dsn=dsn,
        object_storage_adapter=obj_adapter_b,
        chunk_size=16384,
        stream_recheck_interval_seconds=0.05,
        stream_recheck_byte_threshold=16384,
        sandbox_resolver=_sbx_res,
        sandbox_writer=_sbx_wr,
    )
    obj_adapter_a._secrets = replica_a.secret_registry
    obj_adapter_b._secrets = replica_b.secret_registry

    report = {
        'postgres_backend': replica_a.storage_backend,
        'crypto_backend': replica_a.keys.crypto_backend,
        'checks': {},
    }
    try:
        assert replica_a.storage_backend == 'postgresql', replica_a.storage_backend
        assert replica_a.keys.crypto_backend == 'cryptography-aes-256-gcm', replica_a.keys.crypto_backend
        report['checks']['pg_and_aesgcm_active'] = True

        # 1. Cross-replica policy CAS & descriptor read + RFC 9110 Range read
        replica_a.put_preview_policy(
            tenant_id=tenant,
            principal_id='admin',
            payload={'expected_version': 0, 'policy': {'max_pages': 30, 'allow_external_save_as': True}, 'reason': 'live-pg-test'},
        )
        pol_b = replica_b.get_preview_policy(tenant_id=tenant, principal_id='admin')
        assert pol_b['effective']['max_pages'] == 30 and pol_b['scope_version'] == 1
        report['checks']['cross_replica_policy_sync'] = True

        desc_a = replica_a.resolve_preview(
            tenant_id=tenant,
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 's-pg-1', 'path': '/mnt/user-data/workspace/multi.md'},
        )
        desc_b = replica_b.get_descriptor(
            tenant_id=tenant,
            principal_id='alice',
            descriptor_id=desc_a['descriptor_id'],
        )
        assert desc_b['descriptor_id'] == desc_a['descriptor_id']
        stream_b = replica_b.open_content_stream(
            tenant_id=tenant,
            principal_id='alice',
            descriptor_id=desc_a['descriptor_id'],
            method='GET',
            range_header='bytes=0-127',
            download=True,
        )
        try:
            assert stream_b.status_code == 206
            body = b''.join(stream_b.chunks or ())
            assert body == sandbox_files['/mnt/user-data/workspace/multi.md'][:128]
        finally:
            stream_b.close()
        report['checks']['cross_replica_descriptor_and_range_aesgcm'] = True

        # 2. Cross-replica live Range lease revocation + BP03R2 erasure
        long_stream_a = replica_a.open_content_stream(
            tenant_id=tenant,
            principal_id='alice',
            descriptor_id=desc_a['descriptor_id'],
            method='GET',
            download=True,
        )
        try:
            it = iter(long_stream_a.chunks)
            first_chunk = next(it)
            assert len(first_chunk) > 0
            # Replica B erases the session -> Replica A's active Range stream MUST abort on next chunk check!
            erasure_res = replica_b.erase_session_previews(
                tenant_id=tenant,
                session_id='s-pg-1',
                actor_principal_id='alice',
                reason='cross-replica-erasure',
            )
            assert erasure_res['state'] == 'verified_erased', erasure_res
            aborted = False
            try:
                for _ in it:
                    pass
            except (PermissionError, PreviewForbiddenError):
                aborted = True
            assert aborted, 'Replica A in-flight Range stream did NOT abort after Replica B erasure!'
        finally:
            long_stream_a.close()
        # Replica A immediately rejects descriptor lookup after Replica B erasure
        denied_a = False
        try:
            replica_a.get_descriptor(tenant_id=tenant, principal_id='alice', descriptor_id=desc_a['descriptor_id'])
        except PreviewForbiddenError:
            denied_a = True
        assert denied_a
        report['checks']['cross_replica_bp03r2_erasure_and_stream_abort'] = True

        # 3. Optional Real Boundary-3 Worker (LibreOffice + Poppler + FFmpeg) verification
        worker_url = os.environ.get('VERONICA_PREVIEW_WORKER_URL', '').strip()
        if worker_url:
            with urlrequest.urlopen(f'{worker_url.rstrip("/")}/healthz', timeout=5) as hresp:
                hdoc = json.loads(hresp.read().decode('utf-8'))
            report['worker_health'] = hdoc
            d_pdf = replica_a.resolve_preview(
                tenant_id=tenant,
                principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 's-pg-worker', 'path': '/mnt/user-data/workspace/sample.pdf'},
            )
            ct_p, png_p, _ = replica_b.get_page_resource(
                tenant_id=tenant, principal_id='alice', descriptor_id=d_pdf['descriptor_id'], page_index=1
            )
            assert ct_p == 'image/png' and png_p.startswith(b'\x89PNG\r\n\x1a\n'), (ct_p, png_p[:8])

            d_docx = replica_a.resolve_preview(
                tenant_id=tenant,
                principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 's-pg-worker', 'path': '/mnt/user-data/workspace/sample.docx'},
            )
            ct_d, png_d, _ = replica_b.get_page_resource(
                tenant_id=tenant, principal_id='alice', descriptor_id=d_docx['descriptor_id'], page_index=1
            )
            assert ct_d == 'image/png' and png_d.startswith(b'\x89PNG\r\n\x1a\n'), (ct_d, png_d[:8])
            report['checks']['real_worker_pdf_and_docx_png_rasterization'] = True

        # 4. Optional Real MinIO / S3 conditional writes (`If-None-Match: *` and `If-Match`)
        s3_ep = os.environ.get('VERONICA_TEST_S3_ENDPOINT', '').strip()
        if s3_ep:
            s3_ak = os.environ['VERONICA_TEST_S3_ACCESS_KEY']
            s3_sk = os.environ['VERONICA_TEST_S3_SECRET_KEY']
            s3_bkt = os.environ['VERONICA_TEST_S3_BUCKET']
            for svc in (replica_a, replica_b):
                svc.secret_registry.register_secret(
                    'minio-live-sec',
                    tenant_id=tenant,
                    service_identity='minio',
                    purpose='storage_object_access',
                    auth_mode='s3_sigv4',
                    secret_value=f'{s3_ak}:{s3_sk}',
                    allowed_endpoints=[s3_ep],
                )
            conn = replica_a.governance.create_connection(
                tenant_id=tenant,
                payload={
                    'connection_id': 'minio-live',
                    'backend_kind': 'object_storage',
                    'provider': 'minio',
                    'endpoint_url': s3_ep,
                    'region': 'us-east-1',
                    'path_style': True,
                    'allow_private_endpoint': True,
                    'logical_secret_id': 'minio-live-sec',
                    'allowed_buckets': [s3_bkt],
                    'allowed_prefixes': ['preview-e2e/'],
                    'allowed_operations': ['read', 'write_overwrite', 'write_create'],
                },
                actor_principal_id='admin',
            )
            probed = replica_a.probe_storage_connection(
                tenant_id=tenant, connection_id='minio-live', actor_principal_id='admin'
            )
            assert probed['probe']['ok'], probed
            replica_a.governance.transition_connection(
                tenant_id=tenant,
                connection_id='minio-live',
                target_state='active',
                expected_version=probed['connection']['version'],
                actor_principal_id='admin',
            )
            # Create-only copy from sandbox to real MinIO via If-None-Match: *
            d_src = replica_a.resolve_preview(
                tenant_id=tenant,
                principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 's-pg-s3', 'path': '/mnt/user-data/workspace/multi.md'},
            )
            key = f'preview-e2e/note-{int(time.time())}.md'
            copy1 = replica_a.apply_edit(
                tenant_id=tenant,
                principal_id='alice',
                descriptor_id=d_src['descriptor_id'],
                payload={
                    'save_mode': 'save_as_copy',
                    'content_utf8': '# Created on Live MinIO\n',
                    'idempotency_key': f'idem-minio-c1-{int(time.time())}',
                    'target_source': {
                        'kind': 'object_storage',
                        'tenant_id': tenant,
                        'connection_id': 'minio-live',
                        'bucket': s3_bkt,
                        'object_key': key,
                    },
                },
            )
            assert copy1['ok']
            # Duplicate create-only MUST fail with 412 (native MinIO If-None-Match: *)
            dup_blocked = False
            try:
                replica_b.apply_edit(
                    tenant_id=tenant,
                    principal_id='alice',
                    descriptor_id=d_src['descriptor_id'],
                    payload={
                        'save_mode': 'save_as_copy',
                        'content_utf8': '# Duplicate\n',
                        'idempotency_key': f'idem-minio-c2-{int(time.time())}',
                        'target_source': {
                            'kind': 'object_storage',
                            'tenant_id': tenant,
                            'connection_id': 'minio-live',
                            'bucket': s3_bkt,
                            'object_key': key,
                        },
                    },
                )
            except PreviewPreconditionFailedError as exc:
                dup_blocked = exc.status_code in (409, 412)
            assert dup_blocked, 'MinIO create-only If-None-Match: * did not block duplicate!'

            # Replica B reads the MinIO object & performs CAS overwrite with If-Match
            d_minio = replica_b.resolve_preview(
                tenant_id=tenant,
                principal_id='alice',
                source_payload={
                    'kind': 'object_storage',
                    'tenant_id': tenant,
                    'connection_id': 'minio-live',
                    'bucket': s3_bkt,
                    'object_key': key,
                },
            )
            old_vt = d_minio['edit_capability']['version_token']
            ov1 = replica_b.apply_edit(
                tenant_id=tenant,
                principal_id='alice',
                descriptor_id=d_minio['descriptor_id'],
                payload={
                    'save_mode': 'in_place_overwrite',
                    'content_utf8': '# Overwritten via If-Match\n',
                    'expected_version_token': old_vt,
                    'idempotency_key': f'idem-minio-ov1-{int(time.time())}',
                },
            )
            assert ov1['ok']
            report['checks']['real_minio_s3_conditional_writes'] = True

        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    finally:
        replica_a.close()
        replica_b.close()


if __name__ == '__main__':
    raise SystemExit(main())
