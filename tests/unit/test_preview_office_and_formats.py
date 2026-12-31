"""Comprehensive unit, security & transport tests for Boundary-4 Office Engines, WOPI Host, ONLYOFFICE JWT, WPS & Full-Format Parsing."""

from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from urllib import error as urlerror
from urllib import request as urlrequest
import zipfile

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.office_engine_boundary import (
    OfficeEngineError,
    sign_hs256_jwt,
    verify_hs256_jwt,
)
from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry
from veronica.http_server import _VeronicaThreadingHTTPServer
from veronica.preview_contract import (
    OfficeEngineConfig,
    PreviewContractError,
    TenantPreviewPolicy,
)
from veronica.preview_formats import (
    check_content_safety,
    detect_real_format,
    extract_office_document_pages,
)
from veronica.preview_service import PreviewService, SourceSnapshot
from veronica.tenant_runtime import MultiTenantPlatformRuntime, _make_multitenant_handler


def _make_minimal_pptx(slides: list[dict[str, str]]) -> bytes:
    """Create a valid OOXML .pptx archive with decorative slide numbers, ctrTitle/title placeholders, body text & speaker notes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
            '</Types>',
        )
        sld_ids = []
        pres_rels = []
        for idx, slide in enumerate(slides, start=1):
            sld_ids.append(f'<p:sldId id="{255 + idx}" r:id="rId{idx}"/>')
            pres_rels.append(
                f'<Relationship Id="rId{idx}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
                f'Target="slides/slide{idx}.xml"/>'
            )
            num_badge = slide.get('decorative_num', f'0{idx}')
            title = slide.get('title', f'Slide Title {idx}')
            body = slide.get('body', f'Body copy {idx}')
            ph_type = 'ctrTitle' if idx == 1 else 'title'
            slide_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<p:cSld><p:spTree>'
                # Deliberately put decorative slide number FIRST before title placeholder
                '<p:sp><p:nvSpPr><p:cNvPr id="2" name="SlideNumber"/><p:nvPr><p:ph type="sldNum"/></p:nvPr></p:nvSpPr>'
                f'<p:txBody><a:p><a:r><a:t>{num_badge}</a:t></a:r></a:p></p:txBody></p:sp>'
                f'<p:sp><p:nvSpPr><p:cNvPr id="3" name="Title"/><p:nvPr><p:ph type="{ph_type}"/></p:nvPr></p:nvSpPr>'
                f'<p:txBody><a:p><a:r><a:t>{title}</a:t></a:r></a:p></p:txBody></p:sp>'
                '<p:sp><p:nvSpPr><p:cNvPr id="4" name="Body"/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
                f'<p:txBody><a:p><a:r><a:t>{body}</a:t></a:r></a:p></p:txBody></p:sp>'
                '</p:spTree></p:cSld></p:sld>'
            )
            zf.writestr(f'ppt/slides/slide{idx}.xml', slide_xml)
            if slide.get('notes'):
                notes_xml = (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                    '<p:cSld><p:spTree>'
                    '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes"/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
                    f'<p:txBody><a:p><a:r><a:t>{slide["notes"]}</a:t></a:r></a:p></p:txBody></p:sp>'
                    '</p:spTree></p:cSld></p:notes>'
                )
                zf.writestr(f'ppt/notesSlides/notesSlide{idx}.xml', notes_xml)
                zf.writestr(
                    f'ppt/slides/_rels/slide{idx}.xml.rels',
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    f'<Relationship Id="rIdNotes{idx}" '
                    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" '
                    f'Target="../notesSlides/notesSlide{idx}.xml"/>'
                    '</Relationships>',
                )
        zf.writestr(
            'ppt/presentation.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<p:sldIdLst>{"".join(sld_ids)}</p:sldIdLst></p:presentation>',
        )
        zf.writestr(
            'ppt/_rels/presentation.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(pres_rels)}</Relationships>',
        )
    return buf.getvalue()


def _make_minimal_docx(text: str, *, include_vba_macro: bool = False) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>',
        )
        zf.writestr(
            'word/document.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>',
        )
        if include_vba_macro:
            zf.writestr('word/vbaProject.bin', b'MZ-fake-macro-payload')
    return buf.getvalue()


def _make_minimal_png() -> bytes:
    """Create a valid 1x1 RGB PNG using Python stdlib only."""
    import struct
    import zlib

    def _chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack('>I', len(payload)) + tag + payload + struct.pack('>I', zlib.crc32(tag + payload) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b'\x00\x11\x22\x33')
    return b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr) + _chunk(b'IDAT', idat) + _chunk(b'IEND', b'')


def _make_minimal_odf(
    kind: str,
    *,
    text: str = 'Hello ODF',
    extra_content_xml: str = '',
    extra_members: dict[str, bytes | str] | None = None,
    manifest_xml: str | bytes | None = None,
    mimetype_override: bytes | None = None,
    include_manifest: bool = True,
    content_override: bytes | None = None,
    manifest_last: bool = False,
) -> bytes:
    """Create a valid or adversarial OpenDocument (.odt/.odp/.ods) ZIP package."""
    mimes = {
        'odt': b'application/vnd.oasis.opendocument.text',
        'odp': b'application/vnd.oasis.opendocument.presentation',
        'ods': b'application/vnd.oasis.opendocument.spreadsheet',
    }
    mime_bytes = mimetype_override if mimetype_override is not None else mimes[kind]
    if content_override is not None:
        content_bytes = content_override
    elif kind == 'ods':
        content_bytes = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content '
            'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
            'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
            'xmlns:xlink="http://www.w3.org/1999/xlink">'
            f'<office:body><office:spreadsheet><table:table table:name="Sheet1">'
            f'<table:table-row><table:table-cell><text:p>{text}</text:p></table:table-cell></table:table-row>'
            f'</table:table>{extra_content_xml}</office:spreadsheet></office:body></office:document-content>'
        ).encode('utf-8')
    elif kind == 'odp':
        content_bytes = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content '
            'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
            'xmlns:xlink="http://www.w3.org/1999/xlink">'
            f'<office:body><office:presentation><draw:page draw:name="Slide1">'
            f'<text:p>{text}</text:p>{extra_content_xml}</draw:page>'
            '</office:presentation></office:body></office:document-content>'
        ).encode('utf-8')
    else:
        content_bytes = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content '
            'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
            'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
            'xmlns:xlink="http://www.w3.org/1999/xlink">'
            f'<office:body><office:text><text:p>{text}</text:p>{extra_content_xml}</office:text></office:body>'
            '</office:document-content>'
        ).encode('utf-8')

    default_manifest = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
        f'<manifest:file-entry manifest:full-path="/" manifest:version="1.3" manifest:media-type="{mimes[kind].decode("ascii")}"/>'
        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
        '</manifest:manifest>'
    )
    eff_manifest = manifest_xml if manifest_xml is not None else default_manifest

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('mimetype', mime_bytes)
        if include_manifest and not manifest_last:
            zf.writestr('META-INF/manifest.xml', eff_manifest)
        zf.writestr('content.xml', content_bytes)
        for name, val in (extra_members or {}).items():
            zf.writestr(name, val)
        if include_manifest and manifest_last:
            zf.writestr('META-INF/manifest.xml', eff_manifest)
    return buf.getvalue()


class PreviewOfficeContractAndFormatTests(unittest.TestCase):
    def test_office_engine_config_fail_closed_validation(self) -> None:
        # Default is safe minimal_local
        default_pol = TenantPreviewPolicy.default()
        self.assertEqual(default_pol.office_engine.provider, 'minimal_local')
        self.assertFalse(default_pol.office_engine.allow_office_edit)
        self.assertTrue(default_pol.office_engine.allow_office_present)

        # Unknown provider fails closed
        with self.assertRaises(PreviewContractError):
            OfficeEngineConfig.from_payload({'provider': 'evil_unknown'})

        # Unknown fallback fails closed
        with self.assertRaises(PreviewContractError):
            OfficeEngineConfig.from_payload({'provider': 'minimal_local', 'fallback_policy': 'allow_anything'})

        # Remote provider without endpoint_url fails closed
        with self.assertRaises(PreviewContractError):
            OfficeEngineConfig.from_payload({'provider': 'collabora_wopi'})

        # ONLYOFFICE / WPS without logical_secret_id fail closed
        with self.assertRaises(PreviewContractError):
            OfficeEngineConfig.from_payload({
                'provider': 'onlyoffice',
                'endpoint_url': 'http://onlyoffice.internal:80',
            })
        with self.assertRaises(PreviewContractError):
            OfficeEngineConfig.from_payload({
                'provider': 'wps_weboffice',
                'endpoint_url': 'https://wps.internal',
            })

        # URL with embedded credentials fails closed
        with self.assertRaises(PreviewContractError):
            OfficeEngineConfig.from_payload({
                'provider': 'collabora_wopi',
                'endpoint_url': 'https://user:pass@collabora.internal:9980',
            })

        # Valid Collabora WOPI config passes
        cfg = OfficeEngineConfig.from_payload({
            'provider': 'collabora_wopi',
            'endpoint_url': 'http://collabora.internal:9980',
            'public_frame_origin': 'https://office.example.com',
            'wopi_host_base_url': 'http://veronica-control:8080',
            'fallback_policy': 'fallback_to_raster',
            'allow_office_edit': True,
            'allow_office_present': True,
        })
        self.assertEqual(cfg.provider, 'collabora_wopi')
        self.assertTrue(cfg.allow_office_edit)

    def test_pptx_outline_extracts_title_placeholders_and_speaker_notes(self) -> None:
        pptx_bytes = _make_minimal_pptx([
            {
                'decorative_num': '01',
                'title': 'Q4 Enterprise Platform Architecture',
                'body': 'Zero external core dependencies',
                'notes': 'Welcome everyone to the Q4 review.',
            },
            {
                'decorative_num': '02',
                'title': 'Security &amp; Multi-Tenant Isolation',
                'body': 'BP03R2 cryptographic erasure',
                'notes': 'Emphasize fail-closed boundaries.',
            },
        ])
        det = detect_real_format('deck.pptx', pptx_bytes)
        self.assertEqual(det.format, 'pptx')
        self.assertTrue(det.safe_for_preview)

        extracted = extract_office_document_pages(pptx_bytes, 'pptx')
        pages = extracted['pages']
        outline = extracted['outline']
        self.assertEqual(len(pages), 2)
        # Must extract real OOXML ctrTitle / title placeholders, NOT decorative slide numbers "01"/"02"
        self.assertEqual(outline[0]['title'], 'Q4 Enterprise Platform Architecture')
        self.assertEqual(outline[1]['title'], 'Security & Multi-Tenant Isolation')
        self.assertEqual(pages[0]['notes'], 'Welcome everyone to the Q4 review.')
        self.assertEqual(pages[1]['notes'], 'Emphasize fail-closed boundaries.')

    def test_hs256_jwt_strict_verification(self) -> None:
        secret = 'super-secret-onlyoffice-jwt-key-32bytes'
        tok = sign_hs256_jwt({'sub': 's1', 'status': 2, 'exp': time.time() + 120}, secret)
        claims = verify_hs256_jwt(tok, secret)
        self.assertEqual(claims['status'], 2)

        # Tampered signature rejected
        parts = tok.split('.')
        tampered = f'{parts[0]}.{parts[1]}.AAAA'
        with self.assertRaises(OfficeEngineError):
            verify_hs256_jwt(tampered, secret)

        # alg=none rejected
        import base64
        none_hdr = base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').rstrip(b'=').decode('ascii')
        with self.assertRaises(OfficeEngineError):
            verify_hs256_jwt(f'{none_hdr}.{parts[1]}.', secret)

        # Expired token rejected
        expired_tok = sign_hs256_jwt({'sub': 's1', 'exp': time.time() - 10}, secret)
        with self.assertRaises(OfficeEngineError):
            verify_hs256_jwt(expired_tok, secret)

    def test_pdf_active_script_blocked_by_bp03r3(self) -> None:
        malicious_pdf = b'%PDF-1.7\n1 0 obj << /Type /Catalog /OpenAction << /S /JavaScript /JS (app.alert(1)) >> >> endobj\n%%EOF'
        outcome, reason, _ = check_content_safety(malicious_pdf, 'pdf', subject='test-pdf-active')
        self.assertEqual(outcome, 'failed')
        self.assertIn('pdf', reason)

    def test_macos_pdfkit_isolated_rasterization_and_force_minimal_guard(self) -> None:
        import shutil
        import sys
        from veronica.preview_worker_service import IsolatedLocalConversionWorker

        # Valid 1-page minimal PDF with real cross-reference table & MediaBox
        minimal_valid_pdf = (
            b'%PDF-1.4\n'
            b'1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n'
            b'2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n'
            b'3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >> endobj\n'
            b'xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n'
            b'trailer << /Size 4 /Root 1 0 R >>\nstartxref\n183\n%%EOF\n'
        )
        # force_minimal=True MUST never invoke host binaries (P0-13)
        w_min = IsolatedLocalConversionWorker(force_minimal=True)
        res_min = w_min.probe_and_convert(
            tenant_id='t1',
            session_id='s1',
            job_id='j_min',
            attempt=1,
            source_version='v1',
            policy_version=1,
            filename='sample.pdf',
            data=minimal_valid_pdf,
            detected_format='pdf',
            max_pages=5,
        )
        self.assertTrue(res_min['ok'])
        self.assertEqual(res_min['converter_id'], 'stdlib-pdf-metadata')
        self.assertEqual(res_min['rendered_pages'], [])

        if sys.platform == 'darwin' and shutil.which('swift'):
            w_darwin = IsolatedLocalConversionWorker(force_minimal=False)
            res = w_darwin.probe_and_convert(
                tenant_id='t1',
                session_id='s1',
                job_id='j_pdfkit',
                attempt=1,
                source_version='v1',
                policy_version=1,
                filename='sample.pdf',
                data=minimal_valid_pdf,
                detected_format='pdf',
                max_pages=5,
            )
            self.assertTrue(res['ok'])
            self.assertIn(res['converter_id'], ('isolated-poppler', 'isolated-macos-pdfkit'))
            self.assertEqual(res['page_count'], 1)
            self.assertEqual(len(res['rendered_pages']), 1)
            self.assertEqual(res['rendered_pages'][0]['mime_type'], 'image/png')
            self.assertGreater(res['rendered_pages'][0]['width'], 0)
            self.assertGreater(res['rendered_pages'][0]['height'], 0)
            self.assertIsNone(res['degraded_reason'])


class WopiAndOnlyOfficeEndToEndTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.files: dict[str, bytes] = {
            '/workspace/plan.docx': _make_minimal_docx('Initial Version 1'),
            '/workspace/deck.pptx': _make_minimal_pptx([
                {'title': 'Board Deck', 'body': 'Slide 1 body', 'notes': 'Speaker note 1'}
            ]),
        }
        self.deliveries: dict[str, tuple[str, bytes]] = {
            'rev_doc_1': ('contract.docx', _make_minimal_docx('Immutable Contract V1')),
        }
        self.published_revisions: list[dict] = []

        self.secrets = LogicalSecretRegistry()
        self.secrets.register_secret(
            'sec_onlyoffice_jwt',
            tenant_id='t1',
            service_identity='onlyoffice',
            purpose='office_engine_access',
            auth_mode='hmac',
            secret_value='onlyoffice-prod-jwt-secret-key-256bit',
        )
        self.secrets.register_secret(
            'sec_wps_app',
            tenant_id='t1',
            service_identity='wps_weboffice',
            purpose='office_engine_access',
            auth_mode='hmac',
            secret_value=json.dumps({'app_id': 'wps_corp_01', 'app_secret': 'wps-secret-key-at-least-32-bytes!'}),
        )

        def _sbx_resolve(*, tenant_id, principal_id, session_id, path, max_bytes=None):
            if path not in self.files:
                raise FileNotFoundError(path)
            raw = self.files[path]
            ver = f'sbx:{hashlib.sha256(raw).hexdigest()[:32]}:{len(raw)}'
            from veronica.preview_contract import PreviewSource
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename=Path(path).name,
                declared_mime=None,
                byte_length=len(raw),
                version_token=ver,
                sha256=hashlib.sha256(raw).hexdigest(),
                raw_bytes=raw,
                immutable_source=False,
                supports_in_place_write=True,
            )

        def _sbx_write(*, tenant_id, principal_id, session_id, path, data, expected_version_token, create_only):
            if create_only and path in self.files:
                raise FileExistsError(path)
            if not create_only and expected_version_token:
                cur = self.files.get(path, b'')
                cur_ver = f'sbx:{hashlib.sha256(cur).hexdigest()[:32]}:{len(cur)}'
                if expected_version_token != cur_ver:
                    from veronica.preview_service import PreviewPreconditionFailedError
                    raise PreviewPreconditionFailedError('cas-mismatch', status_code=409, current_version_token=cur_ver)
            self.files[path] = data
            return {'version_token': f'sbx:{hashlib.sha256(data).hexdigest()[:32]}:{len(data)}'}

        def _del_resolve(*, tenant_id, principal_id, session_id, revision_id, asset_id=None, asset_path=None):
            if revision_id not in self.deliveries:
                raise FileNotFoundError(revision_id)
            fname, raw = self.deliveries[revision_id]
            return {'filename': fname, 'revision_id': revision_id, 'status': 'available'}, raw

        def _del_publish(*, tenant_id, principal_id, session_id, filename, data, idempotency_key, source_revision_id, source_sha256, title, description):
            new_rev = f'rev_doc_{len(self.deliveries) + 1}'
            self.deliveries[new_rev] = (filename, data)
            rec = {'revision_id': new_rev, 'filename': filename, 'source_revision_id': source_revision_id}
            self.published_revisions.append(rec)
            return rec

        self.svc = PreviewService(
            data_dir=self.root,
            secret_registry=self.secrets,
            sandbox_resolver=_sbx_resolve,
            sandbox_writer=_sbx_write,
            delivery_resolver=_del_resolve,
            delivery_publisher=_del_publish,
        )

    def tearDown(self) -> None:
        self.svc.close()
        self._tmp.cleanup()

    def _enable_office_policy(self, provider: str, endpoint_url: str, *, secret_id: str | None = None, allow_edit: bool = True, fallback: str = 'fallback_to_minimal') -> None:
        cur = self.svc.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        pol = dict(cur['effective'])
        pol['office_engine'] = {
            'provider': provider,
            'endpoint_url': endpoint_url,
            'public_frame_origin': endpoint_url,
            'logical_secret_id': secret_id,
            'wopi_host_base_url': 'http://veronica-control:8080',
            'fallback_policy': fallback,
            'allow_office_edit': allow_edit,
            'allow_office_present': True,
            'session_ttl_seconds': 600,
        }
        for fmt in ('docx', 'pptx', 'xlsx'):
            pol['formats'][fmt]['allow_edit'] = allow_edit
        self.svc.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur['scope_version'], 'policy': pol, 'reason': 'enable-office-test'},
        )

    def test_wopi_full_lifecycle_locks_conflict_cas_bp03r3_and_erasure(self) -> None:
        self._enable_office_policy('collabora_wopi', 'http://127.0.0.1:19980', allow_edit=True)

        desc = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess1', 'path': '/workspace/plan.docx'},
        )
        self.assertEqual(desc['representation']['isolation_tier'], 'office_engine_frame')
        self.assertEqual(desc['edit_capability']['edit_mode'], 'office_session')
        self.assertEqual(desc['office_engine_provider'], 'collabora_wopi')
        self.assertIsNotNone(desc['office_session_url'])

        # Issue WOPI session
        sess = self.svc.office_sessions.create_office_session(
            tenant_id='t1',
            principal_id='alice',
            descriptor_id=desc['descriptor_id'],
            mode='edit',
            wopi_host_base_url='http://veronica-control:8080',
        )
        sid = sess['session_id']
        tok = sess['access_token']

        # Wrong token -> 401
        with self.assertRaises(OfficeEngineError) as cm:
            self.svc.office_sessions.wopi_check_file_info(session_id=sid, access_token='voff_wrong')
        self.assertEqual(cm.exception.status_code, 401)

        # CheckFileInfo + GetFile
        info = self.svc.office_sessions.wopi_check_file_info(session_id=sid, access_token=tok)
        self.assertEqual(info['BaseFileName'], 'plan.docx')
        self.assertTrue(info['UserCanWrite'])
        self.assertTrue(info['SupportsLocks'])
        raw, ver, _ = self.svc.office_sessions.wopi_get_file(session_id=sid, access_token=tok)
        self.assertEqual(raw, self.files['/workspace/plan.docx'])
        self.assertTrue(ver.startswith('sbx:'))

        # PutFile on unlocked non-empty file -> 409 X-WOPI-Lock: ""
        st, hdrs, _ = self.svc.office_sessions.wopi_put_file(
            session_id=sid, access_token=tok, lock_id='', raw_bytes=_make_minimal_docx('Updated V2')
        )
        self.assertEqual(st, 409)
        self.assertEqual(hdrs['X-WOPI-Lock'], '')

        # LOCK -> 200; conflicting LOCK -> 409 with existing X-WOPI-Lock
        st, _ = self.svc.office_sessions.wopi_handle_lock_operation(
            session_id=sid, access_token=tok, override='LOCK', lock_id='lock-A'
        )
        self.assertEqual(st, 200)
        st_conflict, hdrs_conflict = self.svc.office_sessions.wopi_handle_lock_operation(
            session_id=sid, access_token=tok, override='LOCK', lock_id='lock-B'
        )
        self.assertEqual(st_conflict, 409)
        self.assertEqual(hdrs_conflict['X-WOPI-Lock'], 'lock-A')

        # GET_LOCK & REFRESH_LOCK & UNLOCK_AND_RELOCK
        st_gl, hdrs_gl = self.svc.office_sessions.wopi_handle_lock_operation(
            session_id=sid, access_token=tok, override='GET_LOCK', lock_id=None
        )
        self.assertEqual(st_gl, 200)
        self.assertEqual(hdrs_gl['X-WOPI-Lock'], 'lock-A')

        st_ref, _ = self.svc.office_sessions.wopi_handle_lock_operation(
            session_id=sid, access_token=tok, override='REFRESH_LOCK', lock_id='lock-A'
        )
        self.assertEqual(st_ref, 200)

        st_relock, _ = self.svc.office_sessions.wopi_handle_lock_operation(
            session_id=sid, access_token=tok, override='LOCK', lock_id='lock-A2', old_lock_id='lock-A'
        )
        self.assertEqual(st_relock, 200)

        # BP03R3 blocks macro-infected DOCX on PutFile!
        macro_docx = _make_minimal_docx('Malicious', include_vba_macro=True)
        with self.assertRaises(Exception) as cm_macro:
            self.svc.office_sessions.wopi_put_file(
                session_id=sid, access_token=tok, lock_id='lock-A2', raw_bytes=macro_docx
            )
        self.assertIn('macro', str(cm_macro.exception).lower())

        # Clean DOCX PutFile with matching lock succeeds & updates underlying storage!
        v2_docx = _make_minimal_docx('Clean Updated Version 2')
        st_put, hdrs_put, body_put = self.svc.office_sessions.wopi_put_file(
            session_id=sid, access_token=tok, lock_id='lock-A2', raw_bytes=v2_docx
        )
        self.assertEqual(st_put, 200)
        self.assertTrue(body_put['ok'])
        self.assertEqual(self.files['/workspace/plan.docx'], v2_docx)
        self.assertNotEqual(hdrs_put['X-WOPI-ItemVersion'], ver)

        # UNLOCK
        st_ul, _ = self.svc.office_sessions.wopi_handle_lock_operation(
            session_id=sid, access_token=tok, override='UNLOCK', lock_id='lock-A2'
        )
        self.assertEqual(st_ul, 200)

        # BP03R2 session erasure IMMEDIATELY revokes the Office token!
        self.svc.erase_session_previews_internal(tenant_id='t1', session_id='sess1')
        with self.assertRaises(OfficeEngineError) as cm_erased:
            self.svc.office_sessions.wopi_check_file_info(session_id=sid, access_token=tok)
        self.assertEqual(cm_erased.exception.status_code, 401)

    def test_immutable_delivery_revision_blocks_put_file_and_routes_put_relative(self) -> None:
        self._enable_office_policy('collabora_wopi', 'http://127.0.0.1:19980', allow_edit=True)

        desc = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'delivery_revision', 'session_id': 'sess2', 'revision_id': 'rev_doc_1'},
        )
        # Immutable delivery NEVER grants in_place_overwrite
        self.assertFalse(desc['allowed_actions']['edit_in_place'])
        self.assertIn('save_as_new_revision', desc['edit_capability']['save_modes'])

        # Requesting mode='edit' on immutable delivery fails closed with 403
        with self.assertRaises(OfficeEngineError) as cm_edit:
            self.svc.office_sessions.create_office_session(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc['descriptor_id'],
                mode='edit',
            )
        self.assertEqual(cm_edit.exception.status_code, 403)

        # Opening in 'view' mode works & CheckFileInfo declares ReadOnly=True
        sess = self.svc.office_sessions.create_office_session(
            tenant_id='t1',
            principal_id='alice',
            descriptor_id=desc['descriptor_id'],
            mode='view',
            wopi_host_base_url='http://veronica-control:8080',
        )
        info = self.svc.office_sessions.wopi_check_file_info(
            session_id=sess['session_id'], access_token=sess['access_token']
        )
        self.assertTrue(info['ReadOnly'])
        self.assertFalse(info['UserCanWrite'])

        # PutRelativeFile publishes a brand new delivery revision while keeping rev_doc_1 untouched!
        orig_bytes = self.deliveries['rev_doc_1'][1]
        new_bytes = _make_minimal_docx('Contract V2 Signed')
        st, rel_doc = self.svc.office_sessions.wopi_put_relative_file(
            session_id=sess['session_id'],
            access_token=sess['access_token'],
            suggested_target='contract-v2.docx',
            relative_target=None,
            raw_bytes=new_bytes,
            wopi_host_base_url='http://veronica-control:8080',
        )
        self.assertEqual(st, 200)
        self.assertEqual(rel_doc['new_revision_id'], 'rev_doc_2')
        self.assertIn('access_token=', rel_doc['Url'])
        self.assertNotIn('HostEditUrl', rel_doc)
        self.assertEqual(self.deliveries['rev_doc_1'][1], orig_bytes)
        self.assertEqual(self.deliveries['rev_doc_2'][1], new_bytes)

    def test_onlyoffice_jwt_callback_and_ssrf_origin_rejection(self) -> None:
        # Spin up a tiny local HTTP stub simulating ONLYOFFICE DocumentServer file download
        saved_docx = _make_minimal_docx('ONLYOFFICE Saved V2')

        class _StubOO(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path == '/healthcheck':
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'true')
                elif self.path == '/cache/files/output.docx':
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(saved_docx)
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, fmt, *args) -> None:
                return

        srv = ThreadingHTTPServer(('127.0.0.1', 0), _StubOO)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        # Valid ONLYOFFICE callback test uses explicit platform allowlist for localhost stub
        import os
        prev_allow = os.environ.get('VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS')
        try:
            origin = f'http://127.0.0.1:{port}'
            os.environ['VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS'] = origin
            self._enable_office_policy('onlyoffice', origin, secret_id='sec_onlyoffice_jwt', allow_edit=True)

            probe = self.svc.office_sessions.probe_configured_engine(tenant_id='t1')
            self.assertTrue(probe['ok'])

            desc = self.svc.resolve_preview(
                tenant_id='t1',
                principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': 'sess3', 'path': '/workspace/plan.docx'},
            )
            sess = self.svc.office_sessions.create_office_session(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc['descriptor_id'],
                mode='edit',
            )
            self.assertEqual(sess['engine_provider'], 'onlyoffice')
            self.assertIn('token', sess['config'])

            # Missing JWT -> 401
            with self.assertRaises(OfficeEngineError) as cm_nojwt:
                self.svc.office_sessions.handle_onlyoffice_callback(
                    session_id=sess['session_id'], auth_header=None, payload={'status': 2}
                )
            self.assertEqual(cm_nojwt.exception.status_code, 401)

            secret = 'onlyoffice-prod-jwt-secret-key-256bit'
            # P0-03: Mismatched document key in JWT -> 403
            wrong_key_jwt = sign_hs256_jwt(
                {'payload': {'key': 'osess_other_doc', 'status': 2, 'url': f'{origin}/cache/files/output.docx'}},
                secret,
            )
            with self.assertRaises(OfficeEngineError) as cm_key:
                self.svc.office_sessions.handle_onlyoffice_callback(
                    session_id=sess['session_id'],
                    auth_header=f'Bearer {wrong_key_jwt}',
                    payload={'status': 2},
                )
            self.assertEqual(cm_key.exception.status_code, 403)

            # P0-03: Missing status in signed JWT (even if unsigned body has status=2) -> 401
            no_status_jwt = sign_hs256_jwt(
                {'payload': {'key': sess['session_id'], 'url': f'{origin}/cache/files/output.docx'}},
                secret,
            )
            with self.assertRaises(OfficeEngineError) as cm_st:
                self.svc.office_sessions.handle_onlyoffice_callback(
                    session_id=sess['session_id'],
                    auth_header=f'Bearer {no_status_jwt}',
                    payload={'status': 2},
                )
            self.assertEqual(cm_st.exception.status_code, 401)

            # Cross-origin SSRF / IMDS callback URL -> 403!
            evil_jwt = sign_hs256_jwt(
                {'payload': {'key': sess['session_id'], 'status': 2, 'url': 'http://169.254.169.254/latest/meta-data/'}},
                secret,
            )
            with self.assertRaises(OfficeEngineError) as cm_ssrf:
                self.svc.office_sessions.handle_onlyoffice_callback(
                    session_id=sess['session_id'],
                    auth_header=f'Bearer {evil_jwt}',
                    payload={'status': 2},
                )
            self.assertEqual(cm_ssrf.exception.status_code, 403)

            # Valid JWT with matching session key + status + origin download -> saves cleanly!
            ok_jwt = sign_hs256_jwt(
                {'payload': {'key': sess['session_id'], 'status': 2, 'url': f'{origin}/cache/files/output.docx'}},
                secret,
            )
            cb_res = self.svc.office_sessions.handle_onlyoffice_callback(
                session_id=sess['session_id'],
                auth_header=f'Bearer {ok_jwt}',
                payload={'status': 2},
            )
            self.assertEqual(cb_res, {'error': 0})
            self.assertEqual(self.files['/workspace/plan.docx'], saved_docx)
        finally:
            if prev_allow is not None:
                os.environ['VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS'] = prev_allow
            else:
                os.environ.pop('VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS', None)
            srv.shutdown()
            srv.server_close()

    def test_wps_weboffice_and_fail_closed_fallback(self) -> None:
        # WPS WebOffice uses LogicalSecretRegistry (zero hardcoded secrets)
        self._enable_office_policy('wps_weboffice', 'https://wps.internal.test', secret_id='sec_wps_app', allow_edit=False)
        desc = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess4', 'path': '/workspace/deck.pptx'},
        )
        self.assertTrue(desc['allowed_actions']['present'])
        sess = self.svc.office_sessions.create_office_session(
            tenant_id='t1',
            principal_id='alice',
            descriptor_id=desc['descriptor_id'],
            mode='present',
        )
        self.assertEqual(sess['engine_provider'], 'wps_weboffice')
        self.assertTrue(sess['readonly'])
        self.assertFalse(sess['supports_edit'])
        self.assertEqual(sess['maturity'], 'prototype_launch_only')
        self.assertIn('_w_signature=', sess['launch_url'])
        self.assertIn('simple=1', sess['launch_url'])

        # Fail-closed raster_worker policy when only minimal_local worker is attached -> denies preview!
        cur = self.svc.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        pol = dict(cur['effective'])
        pol['office_engine'] = {
            'provider': 'raster_worker',
            'endpoint_url': None,
            'public_frame_origin': None,
            'logical_secret_id': None,
            'wopi_host_base_url': None,
            'fallback_policy': 'fail_closed',
            'allow_office_edit': False,
            'allow_office_present': True,
            'session_ttl_seconds': 600,
        }
        self.svc.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur['scope_version'], 'policy': pol, 'reason': 'fail-closed-test'},
        )
        fc_desc = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess4', 'path': '/workspace/deck.pptx'},
        )
        self.assertFalse(fc_desc['allowed_actions']['render'])
        self.assertEqual(fc_desc['degraded_reason'], 'office-raster-worker-unavailable-fail-closed')

    def test_security_hardening_readonly_mode_download_guard_odf_and_probe_ssrf(self) -> None:
        import os

        # Truly non-editable formats MUST STILL reject allow_edit=True fail-closed;
        # OOXML + ODF formats backed by full pre-write safety scanners accept allow_edit=True.
        from veronica.preview_contract import FormatPolicyRule
        for readonly_fmt in ('image', 'pdf', 'video', 'audio', 'binary'):
            with self.assertRaises(PreviewContractError, msg=f'{readonly_fmt} must remain read-only'):
                FormatPolicyRule.from_payload(
                    {'allow_preview': True, 'allow_edit': True, 'allow_download': True},
                    fmt=readonly_fmt,
                )
        for writable_fmt in ('docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'):
            rule = FormatPolicyRule.from_payload(
                {'allow_preview': True, 'allow_edit': True, 'allow_download': True},
                fmt=writable_fmt,
            )
            self.assertTrue(rule.allow_edit, f'{writable_fmt} should accept allow_edit=True')

        self._enable_office_policy('collabora_wopi', 'http://127.0.0.1:19980', allow_edit=True)
        desc = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess_sec', 'path': '/workspace/plan.docx'},
        )

        # P0-01: Opening an editable file in 'view' mode MUST NOT grant write/lock permissions!
        view_sess = self.svc.office_sessions.create_office_session(
            tenant_id='t1',
            principal_id='alice',
            descriptor_id=desc['descriptor_id'],
            mode='view',
            wopi_host_base_url='http://veronica-control:8080',
        )
        info = self.svc.office_sessions.wopi_check_file_info(
            session_id=view_sess['session_id'], access_token=view_sess['access_token']
        )
        self.assertTrue(info['ReadOnly'])
        self.assertFalse(info['UserCanWrite'])
        with self.assertRaises(OfficeEngineError) as cm_ro_lock:
            self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=view_sess['session_id'],
                access_token=view_sess['access_token'],
                override='LOCK',
                lock_id='evil-lock',
            )
        self.assertEqual(cm_ro_lock.exception.status_code, 403)

        # P0-01: Cross-provider protocol mismatch rejected (Collabora token cannot call ONLYOFFICE fetch)
        with self.assertRaises(OfficeEngineError) as cm_proto:
            self.svc.office_sessions.wopi_get_file(
                session_id=view_sess['session_id'],
                access_token=view_sess['access_token'],
                expected_provider='onlyoffice',
            )
        self.assertEqual(cm_proto.exception.status_code, 403)

        # P0-A: Monotonic WOPI lock_generation never resets to 1 after UNLOCK & enforces owner_session_id!
        sess_a = self.svc.office_sessions.create_office_session(
            tenant_id='t1',
            principal_id='alice',
            descriptor_id=desc['descriptor_id'],
            mode='edit',
            wopi_host_base_url='http://veronica-control:8080',
        )
        sess_b = self.svc.office_sessions.create_office_session(
            tenant_id='t1',
            principal_id='alice',
            descriptor_id=desc['descriptor_id'],
            mode='edit',
            wopi_host_base_url='http://veronica-control:8080',
        )
        self.assertEqual(
            self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=sess_a['session_id'], access_token=sess_a['access_token'], override='LOCK', lock_id='shared-id'
            )[0],
            200,
        )
        gen1 = self.svc._db.execute(
            'SELECT lock_generation FROM preview_wopi_locks WHERE tenant_id = ?', ('t1',)
        ).fetchone()['lock_generation']
        # P0-A: Session B CANNOT hijack/refresh/unlock Session A's lock even with identical lock_id!
        self.assertEqual(
            self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=sess_b['session_id'], access_token=sess_b['access_token'], override='LOCK', lock_id='shared-id'
            )[0],
            409,
        )
        self.assertEqual(
            self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=sess_b['session_id'], access_token=sess_b['access_token'], override='REFRESH_LOCK', lock_id='shared-id'
            )[0],
            409,
        )
        self.assertEqual(
            self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=sess_b['session_id'], access_token=sess_b['access_token'], override='UNLOCK', lock_id='shared-id'
            )[0],
            409,
        )
        # Session B using the same lock_id string MUST fail PutFile (owner_session_id mismatch!)
        st_b, _, _ = self.svc.office_sessions.wopi_put_file(
            session_id=sess_b['session_id'],
            access_token=sess_b['access_token'],
            lock_id='shared-id',
            raw_bytes=_make_minimal_docx('Session B Hijack Attempt'),
        )
        self.assertEqual(st_b, 409)
        self.assertEqual(
            self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=sess_a['session_id'], access_token=sess_a['access_token'], override='UNLOCK', lock_id='shared-id'
            )[0],
            200,
        )
        self.assertEqual(
            self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=sess_b['session_id'], access_token=sess_b['access_token'], override='LOCK', lock_id='shared-id'
            )[0],
            200,
        )
        gen2 = self.svc._db.execute(
            'SELECT lock_generation FROM preview_wopi_locks WHERE tenant_id = ?', ('t1',)
        ).fetchone()['lock_generation']
        self.assertGreater(gen2, gen1)
        # Clean up lock
        self.svc.office_sessions.wopi_handle_lock_operation(
            session_id=sess_b['session_id'], access_token=sess_b['access_token'], override='UNLOCK', lock_id='shared-id'
        )

        # P1-D: EditCapability contract round-trip accepts 50 MiB for office_session and rejects >4 MiB for text!
        from veronica.preview_contract import EditCapability
        cap_off = EditCapability.from_payload(
            EditCapability(edit_mode='office_session', max_edit_bytes=50 * 1024 * 1024).to_dict()
        )
        self.assertEqual(cap_off.max_edit_bytes, 50 * 1024 * 1024)
        with self.assertRaises(PreviewContractError):
            EditCapability.from_payload(
                EditCapability(edit_mode='direct_text', max_edit_bytes=50 * 1024 * 1024).to_dict()
            )

        # P1-I: mode='present' rejected on non-slide DOCX or when allow_office_present=False
        with self.assertRaises(OfficeEngineError) as cm_pres:
            self.svc.office_sessions.create_office_session(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc['descriptor_id'],
                mode='present',
                wopi_host_base_url='http://veronica-control:8080',
            )
        self.assertEqual(cm_pres.exception.status_code, 403)

        # P1-A: Private/loopback IP probe rejected fail-closed when allowlist is absent
        with self.assertRaises(OfficeEngineError) as cm_probe:
            self.svc.office_sessions.probe_configured_engine(
                tenant_id='t1',
                override_config={'provider': 'collabora_wopi', 'endpoint_url': 'http://127.0.0.1:2375'},
            )
        self.assertEqual(cm_probe.exception.status_code, 403)

        # P0-02: Download-disabled file cannot issue browser-held Office token without trusted engine secret!
        cur = self.svc.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        pol = dict(cur['effective'])
        pol['formats']['docx']['allow_download'] = False
        self.svc.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur['scope_version'], 'policy': pol, 'reason': 'disable-dl'},
        )
        nodl_desc = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess_sec', 'path': '/workspace/plan.docx'},
        )
        prev_sec = os.environ.pop('VERONICA_OFFICE_ENGINE_TRUSTED_SECRET', None)
        try:
            with self.assertRaises(OfficeEngineError) as cm_nodl:
                self.svc.office_sessions.create_office_session(
                    tenant_id='t1',
                    principal_id='alice',
                    descriptor_id=nodl_desc['descriptor_id'],
                    mode='view',
                )
            self.assertEqual(cm_nodl.exception.status_code, 403)

            # With trusted engine channel secret configured, session creates AND GetFile requires the secret!
            os.environ['VERONICA_OFFICE_ENGINE_TRUSTED_SECRET'] = 'trusted-engine-channel-32-bytes!'
            sec_sess = self.svc.office_sessions.create_office_session(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=nodl_desc['descriptor_id'],
                mode='view',
            )
            with self.assertRaises(OfficeEngineError) as cm_nohdr:
                self.svc.office_sessions.wopi_get_file(
                    session_id=sec_sess['session_id'],
                    access_token=sec_sess['access_token'],
                )
            self.assertEqual(cm_nohdr.exception.status_code, 403)
            raw, _, _ = self.svc.office_sessions.wopi_get_file(
                session_id=sec_sess['session_id'],
                access_token=sec_sess['access_token'],
                engine_channel_secret='trusted-engine-channel-32-bytes!',
            )
            self.assertEqual(raw, self.files['/workspace/plan.docx'])
        finally:
            if prev_sec is not None:
                os.environ['VERONICA_OFFICE_ENGINE_TRUSTED_SECRET'] = prev_sec
            else:
                os.environ.pop('VERONICA_OFFICE_ENGINE_TRUSTED_SECRET', None)


    def test_odf_pure_stdlib_scanner_and_wopi_onlyoffice_edit_lifecycle(self) -> None:
        import os
        from veronica.adapters.artifact_scan_boundary import evaluate_predicates, inspect_content
        from veronica.preview_contract import WRITABLE_OFFICE_FORMATS
        from veronica.preview_formats import inspect_zip_office_file

        self.assertEqual(WRITABLE_OFFICE_FORMATS, ('docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'))

        # 1. Clean valid ODT / ODP / ODS with passive hyperlinks, embedded PNG, thumbnail & RDF pass full scan!
        png = _make_minimal_png()
        rich_extras = {
            'Pictures/logo.png': png,
            'Thumbnails/thumbnail.png': png,
            'styles.xml': (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<office:document-styles '
                'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
                'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
                'xmlns:xlink="http://www.w3.org/1999/xlink">'
                '<office:styles><style:background-image xlink:href="Pictures/logo.png"/></office:styles>'
                '</office:document-styles>'
            ),
            'manifest.rdf': (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
                '<rdf:Description rdf:about="content.xml"/>'
                '</rdf:RDF>'
            ),
        }
        rich_content_xml = (
            '<text:p>'
            '<text:a xlink:href="https://docs.oasis-open.org/office/">Spec</text:a>'
            '<text:a xlink:href="http://example.org/info">HTTP</text:a>'
            '<text:a xlink:href="mailto:docs@example.org">Mail</text:a>'
            '<text:a xlink:href="#Section1">Anchor</text:a>'
            '<text:a xlink:href="Pictures/logo.png">Local</text:a>'
            '</text:p>'
            '<draw:frame><draw:image xlink:href="./Pictures/logo.png"/></draw:frame>'
        )
        for kind in ('odt', 'odp', 'ods'):
            clean_pkg = _make_minimal_odf(
                kind,
                text=f'Clean {kind.upper()} V1',
                extra_content_xml=rich_content_xml if kind != 'ods' else '',
                extra_members=rich_extras,
            )
            rep = f'odf-{kind}'
            obs = inspect_content(clean_pkg, rep, subject=f'clean-{kind}')
            self.assertEqual(obs.outcome, 'passed', f'{kind}: {obs}')
            self.assertEqual(obs.reason, 'inspected')
            self.assertTrue(obs.complete)
            preds = evaluate_predicates(
                clean_pkg,
                rep,
                obs,
                scope='s1',
                subject=f'clean-{kind}',
                authorized=True,
                now=100,
                expires=200,
            )
            self.assertTrue(preds['content']['allowed'])
            self.assertTrue(preds['interpretation']['allowed'])
            self.assertTrue(preds['export']['allowed'])

            outcome, reason, closure = check_content_safety(clean_pkg, kind, subject=f'clean-{kind}')
            self.assertEqual(outcome, 'passed', f'{kind}: {reason}')
            self.assertEqual(reason, 'inspected')
            self.assertTrue(bool(closure))

        # 2. Adversarial ODF payloads MUST fail closed!
        adversarial_failed: list[tuple[str, bytes, str]] = [
            (
                'basic-macro-dir',
                _make_minimal_odf('odt', extra_members={'Basic/Standard/Module1.xml': '<script:module/>'}),
                'blocked-member',
            ),
            (
                'scripts-dir',
                _make_minimal_odf('odt', extra_members={'Scripts/python/run.py': b'print(1)'}),
                'blocked-member',
            ),
            (
                'dialogs-dir',
                _make_minimal_odf('odt', extra_members={'Dialogs/dialog-lc.xml': '<dlg/>'}),
                'blocked-member',
            ),
            (
                'configurations2-dir',
                _make_minimal_odf('odt', extra_members={'Configurations2/menubar/menubar.xml': '<menu/>'}),
                'blocked-member',
            ),
            (
                'embedded-object-dir',
                _make_minimal_odf('odt', extra_members={'Object 1/content.xml': '<doc/>'}),
                'blocked-member',
            ),
            (
                'object-replacements-dir',
                _make_minimal_odf('odt', extra_members={'ObjectReplacements/Object 1': png}),
                'blocked-member',
            ),
            (
                'dangerous-extension-js',
                _make_minimal_odf('odt', extra_members={'Pictures/evil.js': b'alert(1)'}),
                'blocked-member',
            ),
            (
                'office-scripts-tag',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<office:scripts><office:script/></office:scripts>',
                ),
                'blocked-member',
            ),
            (
                'script-event-listener-tag',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml=(
                        '<office:event-listeners '
                        'xmlns:script="urn:oasis:names:tc:opendocument:xmlns:script:1.0">'
                        '<script:event-listener script:event-name="dom:load" xlink:href="vnd.sun.star.script:Standard.M.Main"/>'
                        '</office:event-listeners>'
                    ),
                ),
                'blocked-member',
            ),
            (
                'vnd-sun-star-script-href',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<text:a xlink:href="vnd.sun.star.script:Standard.Module1.Main?language=Basic">Run</text:a>',
                ),
                'blocked-member',
            ),
            (
                'vnd-sun-star-command-href',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<text:a xlink:href="vnd.sun.star.command:.uno:RunMacro">Cmd</text:a>',
                ),
                'blocked-member',
            ),
            (
                'javascript-href',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<text:a xlink:href="javascript:alert(1)">Click</text:a>',
                ),
                'blocked-member',
            ),
            (
                'tab-smuggled-javascript-href',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<text:a xlink:href="java&#x09;script:alert(1)">Click</text:a>',
                ),
                'blocked-member',
            ),
            (
                'file-scheme-href',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<text:a xlink:href="file:///etc/passwd">Leak</text:a>',
                ),
                'blocked-member',
            ),
            (
                'xxe-entity-utf8',
                _make_minimal_odf(
                    'odt',
                    content_override=(
                        b'<?xml version="1.0" encoding="UTF-8"?>'
                        b'<!DOCTYPE doc [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>'
                        b'<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"/>'
                    ),
                ),
                'blocked-member',
            ),
            (
                'doctype-utf8',
                _make_minimal_odf(
                    'odt',
                    content_override=(
                        b'<?xml version="1.0" encoding="UTF-8"?>'
                        b'<!DOCTYPE doc>'
                        b'<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"/>'
                    ),
                ),
                'unsafe-xml',
            ),
            (
                'xxe-entity-utf16le',
                _make_minimal_odf(
                    'odt',
                    content_override=(
                        '<?xml version="1.0" encoding="UTF-16"?>'
                        '<!DOCTYPE doc [<!ENTITY xxe "evil">]>'
                        '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"/>'
                    ).encode('utf-16'),
                ),
                'unsafe-xml',
            ),
            (
                'xml-stylesheet-pi',
                _make_minimal_odf(
                    'odt',
                    content_override=(
                        b'<?xml version="1.0" encoding="UTF-8"?>'
                        b'<?xml-stylesheet type="text/xsl" href="https://evil.example/x.xsl"?>'
                        b'<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"/>'
                    ),
                ),
                'unsafe-xml',
            ),
            (
                'encrypted-manifest-after-ciphertext-content',
                _make_minimal_odf(
                    'odt',
                    content_override=b'\xff\xfe\x00\x99\xab\xcd\xefencrypted-ciphertext',
                    manifest_xml=(
                        '<?xml version="1.0" encoding="UTF-8"?>'
                        '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
                        '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
                        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml">'
                        '<manifest:encryption-data manifest:checksum-type="SHA256/1K" manifest:checksum="abc">'
                        '<manifest:algorithm manifest:algorithm-name="http://www.w3.org/2009/xmlenc11#aes256-gcm"/>'
                        '<manifest:key-derivation manifest:key-derivation-name="PBKDF2"/>'
                        '</manifest:encryption-data>'
                        '</manifest:file-entry></manifest:manifest>'
                    ),
                    manifest_last=True,
                ),
                'unsafe-archive',
            ),
            (
                'external-draw-image',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<draw:frame><draw:image xlink:href="https://evil.example/x.png"/></draw:frame>',
                ),
                'blocked-member',
            ),
            (
                'scheme-relative-draw-image',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<draw:frame><draw:image xlink:href="//evil.example/x.png"/></draw:frame>',
                ),
                'blocked-member',
            ),
            (
                'dde-source',
                _make_minimal_odf(
                    'ods',
                    extra_content_xml='<office:dde-source office:dde-application="cmd" office:dde-topic="/c calc"/>',
                ),
                'blocked-member',
            ),
            (
                'database-source-sql',
                _make_minimal_odf(
                    'ods',
                    extra_content_xml='<table:database-source-sql table:database-name="extdb" table:sql-statement="SELECT * FROM secrets"/>',
                ),
                'blocked-member',
            ),
            (
                'database-source-query',
                _make_minimal_odf(
                    'ods',
                    extra_content_xml='<table:database-source-query table:database-name="extdb" table:query-name="q1"/>',
                ),
                'blocked-member',
            ),
            (
                'database-source-table',
                _make_minimal_odf(
                    'ods',
                    extra_content_xml='<table:database-source-table table:database-name="extdb" table:database-table-name="users"/>',
                ),
                'blocked-member',
            ),
            (
                'cell-range-source',
                _make_minimal_odf(
                    'ods',
                    extra_content_xml='<table:cell-range-source table:name="Range1" table:filter-name="calc8"/>',
                ),
                'blocked-member',
            ),
            (
                'script-module-outside-basic',
                _make_minimal_odf(
                    'odt',
                    extra_members={
                        'meta-extra.xml': (
                            '<?xml version="1.0" encoding="UTF-8"?>'
                            '<script:module xmlns:script="http://openoffice.org/2000/script" script:name="Module1">'
                            'Sub Main : Shell("calc") : End Sub'
                            '</script:module>'
                        ),
                    },
                ),
                'blocked-member',
            ),
            (
                'library-embedded-outside-basic',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml=(
                        '<library:libraries xmlns:library="http://openoffice.org/2000/library">'
                        '<library:library-embedded library:name="Standard"/>'
                        '</library:libraries>'
                    ),
                ),
                'blocked-member',
            ),
            (
                'library-linked-outside-basic',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml=(
                        '<library:library-linked xmlns:library="http://openoffice.org/2000/library" library:name="ExtLib"/>'
                    ),
                ),
                'blocked-member',
            ),
            (
                'xml-base-external-hijack',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml=(
                        '<draw:frame xml:base="https://evil.example/">'
                        '<draw:image xlink:href="Pictures/logo.png"/>'
                        '</draw:frame>'
                    ),
                    extra_members={'Pictures/logo.png': png},
                ),
                'blocked-member',
            ),
            (
                'xml-base-traversal-hijack',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml=(
                        '<draw:frame xml:base="../../outside/">'
                        '<draw:image xlink:href="Pictures/logo.png"/>'
                        '</draw:frame>'
                    ),
                    extra_members={'Pictures/logo.png': png},
                ),
                'blocked-member',
            ),
            (
                'xml-base-scheme-relative-hijack',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml=(
                        '<draw:frame xml:base="//evil.example/assets/">'
                        '<draw:image xlink:href="Pictures/logo.png"/>'
                        '</draw:frame>'
                    ),
                    extra_members={'Pictures/logo.png': png},
                ),
                'blocked-member',
            ),
            (
                'xml-base-root-path-hijack',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml=(
                        '<draw:frame xml:base="/etc/">'
                        '<draw:image xlink:href="Pictures/logo.png"/>'
                        '</draw:frame>'
                    ),
                    extra_members={'Pictures/logo.png': png},
                ),
                'blocked-member',
            ),
            (
                'draw-object-ole',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<draw:frame><draw:object-ole/></draw:frame>',
                ),
                'blocked-member',
            ),
            (
                'office-binary-data',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<office:binary-data>AAAA</office:binary-data>',
                ),
                'blocked-member',
            ),
            (
                'secret-aws-key-in-content',
                _make_minimal_odf('odt', text='leaked key AKIAIOSFODNN7EXAMPLE here'),
                'blocked-member',
            ),
            (
                'tag-split-secret-in-content',
                _make_minimal_odf(
                    'odt',
                    extra_content_xml='<text:p><text:span>AKIA</text:span><text:span>IOSFODNN7EXAMPLE</text:span></text:p>',
                ),
                'private-member',
            ),
            (
                'mimetype-mismatch',
                _make_minimal_odf('odt', mimetype_override=b'application/vnd.oasis.opendocument.spreadsheet'),
                'blocked-member',
            ),
        ]
        ods_labels = {'dde-source', 'database-source-sql', 'database-source-query', 'database-source-table', 'cell-range-source'}
        for label, payload, expected_reason in adversarial_failed:
            rep = 'odf-ods' if label in ods_labels else 'odf-odt'
            fmt = 'ods' if label in ods_labels else 'odt'
            obs = inspect_content(payload, rep, subject=f'adv-{label}')
            self.assertEqual(obs.outcome, 'failed', f'{label}: expected failed, got {obs}')
            self.assertEqual(obs.reason, expected_reason, f'{label}: expected {expected_reason}, got {obs.reason}')
            if label != 'mimetype-mismatch':
                safety_out, safety_reason, _ = check_content_safety(payload, fmt, subject=f'adv-{label}')
                self.assertEqual(safety_out, 'failed', f'{label}: check_content_safety got {safety_out}:{safety_reason}')

        # Unknown binary member & missing manifest & missing internal image target MUST return `unresolved` (never `passed`)
        unknown_member_odt = _make_minimal_odf('odt', extra_members={'extra/opaque.dat': b'\x01\x02\x03opaque'})
        obs_unk = inspect_content(unknown_member_odt, 'odf-odt', subject='adv-unknown-member')
        self.assertEqual(obs_unk.outcome, 'unresolved')
        self.assertEqual(obs_unk.reason, 'unknown-member')
        self.assertEqual(check_content_safety(unknown_member_odt, 'odt', subject='adv-unknown-member')[0], 'unresolved')

        # Confirmed `failed` finding in later member MUST override an earlier `unresolved` unknown member!
        hidden_script_after_unk = _make_minimal_odf(
            'odt',
            extra_members={
                'extra/opaque.dat': b'\x01\x02\x03opaque',
                'styles.xml': (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0">'
                    '<office:scripts/></office:document-styles>'
                ),
            },
        )
        obs_hidden = inspect_content(hidden_script_after_unk, 'odf-odt', subject='adv-hidden-failed')
        self.assertEqual(obs_hidden.outcome, 'failed')
        self.assertEqual(obs_hidden.reason, 'blocked-member')

        # ODF ZIP bomb (ratio > 100x) MUST fail closed!
        bomb_odt = _make_minimal_odf(
            'odt',
            content_override=(
                b'<?xml version="1.0" encoding="UTF-8"?>'
                b'<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0">'
                + (b'A' * (2 * 1024 * 1024))
                + b'</office:document-content>'
            ),
        )
        obs_bomb = inspect_content(bomb_odt, 'odf-odt', subject='adv-odf-bomb')
        self.assertEqual(obs_bomb.outcome, 'unresolved')
        self.assertEqual(obs_bomb.reason, 'archive-limit')
        self.assertEqual(check_content_safety(bomb_odt, 'odt', subject='adv-odf-bomb')[0], 'failed')

        # Unknown ODF representation fails closed as unsupported
        self.assertEqual(inspect_content(unknown_member_odt, 'odf-odg', subject='adv-odg').outcome, 'unresolved')

        missing_manifest_odt = _make_minimal_odf('odt', include_manifest=False)
        obs_noman = inspect_content(missing_manifest_odt, 'odf-odt', subject='adv-no-manifest')
        self.assertEqual(obs_noman.outcome, 'unresolved')
        self.assertEqual(obs_noman.reason, 'invalid-archive')

        missing_img_odt = _make_minimal_odf(
            'odt',
            extra_content_xml='<draw:frame><draw:image xlink:href="Pictures/missing.png"/></draw:frame>',
        )
        obs_miss = inspect_content(missing_img_odt, 'odf-odt', subject='adv-missing-img')
        self.assertEqual(obs_miss.outcome, 'unresolved')
        self.assertEqual(obs_miss.reason, 'missing-relationship')

        # Disk-backed streaming inspection rejects ODF macro & encrypted manifest
        with tempfile.TemporaryDirectory() as td:
            p_macro = Path(td) / 'macro.odt'
            p_macro.write_bytes(_make_minimal_odf('odt', extra_members={'Basic/Standard/M.xml': '<m/>'}))
            _, _, err_m = inspect_zip_office_file(p_macro)
            self.assertEqual(err_m, 'office-macro-or-external-link-rejected')

            p_enc = Path(td) / 'enc.odt'
            p_enc.write_bytes(
                _make_minimal_odf(
                    'odt',
                    manifest_xml=(
                        '<?xml version="1.0" encoding="UTF-8"?>'
                        '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
                        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml">'
                        '<manifest:encryption-data><manifest:algorithm/></manifest:encryption-data>'
                        '</manifest:file-entry></manifest:manifest>'
                    ),
                )
            )
            _, _, err_e = inspect_zip_office_file(p_enc)
            self.assertEqual(err_e, 'archive-encrypted-rejected')

        # 3. Full Collabora WOPI edit + PutFile writeback for ODT / ODP / ODS + adversarial PutFile blocks!
        cur = self.svc.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        pol = dict(cur['effective'])
        pol['office_engine'] = {
            'provider': 'collabora_wopi',
            'endpoint_url': 'http://127.0.0.1:19980',
            'public_frame_origin': 'http://127.0.0.1:19980',
            'logical_secret_id': None,
            'wopi_host_base_url': 'http://veronica-control:8080',
            'fallback_policy': 'fallback_to_minimal',
            'allow_office_edit': True,
            'allow_office_present': True,
            'session_ttl_seconds': 600,
        }
        for fmt in ('docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'):
            pol['formats'][fmt]['allow_edit'] = True
        self.svc.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur['scope_version'], 'policy': pol, 'reason': 'enable-odf-edit'},
        )

        expected_doctypes = {'odt': 'text', 'odp': 'presentation', 'ods': 'spreadsheet'}
        for kind, expected_dt in expected_doctypes.items():
            path = f'/workspace/doc.{kind}'
            v1 = _make_minimal_odf(kind, text=f'{kind.upper()} V1')
            v2 = _make_minimal_odf(kind, text=f'{kind.upper()} Clean Saved V2')
            self.files[path] = v1

            desc = self.svc.resolve_preview(
                tenant_id='t1',
                principal_id='alice',
                source_payload={'kind': 'sandbox_file', 'session_id': f'sess_{kind}', 'path': path},
            )
            self.assertEqual(desc['representation']['format'], kind)
            self.assertEqual(desc['representation']['isolation_tier'], 'office_engine_frame')
            self.assertEqual(desc['edit_capability']['edit_mode'], 'office_session')
            self.assertTrue(desc['allowed_actions']['edit_in_place'])

            sess = self.svc.office_sessions.create_office_session(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc['descriptor_id'],
                mode='edit',
                wopi_host_base_url='http://veronica-control:8080',
            )
            self.assertEqual(sess['mode'], 'edit')
            self.assertTrue(sess['supports_edit'])
            self.assertIn(f'v_doctype={expected_dt}', sess['launch_url'])

            sid, tok = sess['session_id'], sess['access_token']
            info = self.svc.office_sessions.wopi_check_file_info(session_id=sid, access_token=tok)
            self.assertTrue(info['UserCanWrite'])
            self.assertFalse(info['ReadOnly'])

            st_lock, _ = self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=sid, access_token=tok, override='LOCK', lock_id=f'lock-{kind}'
            )
            self.assertEqual(st_lock, 200)

            # On ODT, prove every adversarial payload category is blocked on PutFile before mutating storage!
            if kind == 'odt':
                put_block_payloads = [
                    _make_minimal_odf('odt', extra_members={'Basic/Standard/Module1.xml': '<m/>'}),
                    _make_minimal_odf('odt', extra_content_xml='<office:scripts><office:script/></office:scripts>'),
                    _make_minimal_odf('odt', extra_content_xml='<text:a xlink:href="javascript:alert(1)">X</text:a>'),
                    _make_minimal_odf('odt', extra_content_xml='<text:a xlink:href="vnd.sun.star.script:Standard.M.Run">X</text:a>'),
                    _make_minimal_odf(
                        'odt',
                        content_override=b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"/>',
                    ),
                    _make_minimal_odf(
                        'odt',
                        manifest_xml=(
                            '<?xml version="1.0"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
                            '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml">'
                            '<manifest:encryption-data/></manifest:file-entry></manifest:manifest>'
                        ),
                    ),
                    _make_minimal_odf('odt', extra_content_xml='<draw:frame><draw:image xlink:href="https://evil.example/x.png"/></draw:frame>'),
                    _make_minimal_odf('odt', extra_content_xml='<office:dde-source office:dde-application="cmd"/>'),
                    _make_minimal_odf('odt', extra_content_xml='<table:database-source-sql xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" table:database-name="ext"/>'),
                    _make_minimal_odf('odt', extra_content_xml='<script:module xmlns:script="http://openoffice.org/2000/script" script:name="M1"/>'),
                    _make_minimal_odf('odt', extra_content_xml='<draw:frame xml:base="https://evil.example/"><draw:image xlink:href="Pictures/logo.png"/></draw:frame>', extra_members={'Pictures/logo.png': png}),
                    unknown_member_odt,
                    _make_minimal_odf('odt', text='AKIAIOSFODNN7EXAMPLE'),
                ]
                for bad_pkg in put_block_payloads:
                    with self.assertRaises(Exception):
                        self.svc.office_sessions.wopi_put_file(
                            session_id=sid, access_token=tok, lock_id=f'lock-{kind}', raw_bytes=bad_pkg
                        )
                self.assertEqual(self.files[path], v1)

            # Clean ODT/ODP/ODS PutFile succeeds and persists updated bytes!
            st_put, _, body_put = self.svc.office_sessions.wopi_put_file(
                session_id=sid, access_token=tok, lock_id=f'lock-{kind}', raw_bytes=v2
            )
            self.assertEqual(st_put, 200)
            self.assertTrue(body_put['ok'])
            self.assertEqual(self.files[path], v2)

            st_ul, _ = self.svc.office_sessions.wopi_handle_lock_operation(
                session_id=sid, access_token=tok, override='UNLOCK', lock_id=f'lock-{kind}'
            )
            self.assertEqual(st_ul, 200)

        # 4. Verify ONLYOFFICE edit session launch config maps ODT/ODP/ODS documentType & edit permissions cleanly
        prev_allow = os.environ.get('VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS')
        try:
            os.environ['VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS'] = 'http://127.0.0.1:19981'
            cur2 = self.svc.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
            pol2 = dict(cur2['effective'])
            pol2['office_engine'] = {
                'provider': 'onlyoffice',
                'endpoint_url': 'http://127.0.0.1:19981',
                'public_frame_origin': 'http://127.0.0.1:19981',
                'logical_secret_id': 'sec_onlyoffice_jwt',
                'wopi_host_base_url': 'http://veronica-control:8080',
                'fallback_policy': 'fallback_to_minimal',
                'allow_office_edit': True,
                'allow_office_present': True,
                'session_ttl_seconds': 600,
            }
            self.svc.put_preview_policy(
                tenant_id='t1',
                principal_id='admin',
                payload={'expected_version': cur2['scope_version'], 'policy': pol2, 'reason': 'oo-odf-check'},
            )
            oo_types = {'odt': 'word', 'odp': 'slide', 'ods': 'cell'}
            for kind, expected_oo_type in oo_types.items():
                desc_oo = self.svc.resolve_preview(
                    tenant_id='t1',
                    principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': f'sess_oo_{kind}', 'path': f'/workspace/doc.{kind}'},
                )
                sess_oo = self.svc.office_sessions.create_office_session(
                    tenant_id='t1',
                    principal_id='alice',
                    descriptor_id=desc_oo['descriptor_id'],
                    mode='edit',
                )
                self.assertEqual(sess_oo['config']['documentType'], expected_oo_type)
                self.assertEqual(sess_oo['config']['document']['fileType'], kind)
                self.assertTrue(sess_oo['config']['document']['permissions']['edit'])
                self.assertEqual(sess_oo['config']['editorConfig']['mode'], 'edit')
        finally:
            if prev_allow is not None:
                os.environ['VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS'] = prev_allow
            else:
                os.environ.pop('VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS', None)


class OfficeProtocolHttpAndAsgiTransportTests(unittest.TestCase):
    def test_wopi_routes_work_identically_over_asgi_and_native_http(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(data_dir=Path(td))
            try:
                # Seed a real governed grant + agent session on MultiTenantPlatformRuntime
                grant = rt.issue_agent_grant(
                    'acme',
                    'alice',
                    'acme',
                    {
                        'grant_id': 'grant_office_1',
                        'allowed_models': ['gpt-4o-mini'],
                        'allowed_tools': ['sandbox_read_file', 'sandbox_write_file'],
                        'budget_token_limit': 10000,
                    },
                )
                sess_resp = rt.create_agent_session(
                    'acme',
                    'alice',
                    'acme',
                    {'session_id': 'sess_office_1', 'grant_id': grant['grant_id'], 'title': 'Office Transport Test'},
                )
                sess_id = sess_resp['session_id']
                docx_bytes = _make_minimal_docx('Transport Test V1')
                from veronica.preview_contract import PreviewSource
                rt.preview_service._sandbox_resolver = lambda **kw: SourceSnapshot(
                    source=PreviewSource(kind='sandbox_file', session_id=sess_id, path='/w/doc.docx'),
                    filename='doc.docx',
                    declared_mime=None,
                    byte_length=len(docx_bytes),
                    version_token='sbx:v1',
                    sha256=hashlib.sha256(docx_bytes).hexdigest(),
                    raw_bytes=docx_bytes,
                    immutable_source=False,
                    supports_in_place_write=True,
                )

                cur = rt.preview_service.get_preview_policy(tenant_id='acme', principal_id='alice', can_manage=True)
                pol = dict(cur['effective'])
                pol['office_engine'] = {
                    'provider': 'collabora_wopi',
                    'endpoint_url': 'http://127.0.0.1:9980',
                    'public_frame_origin': 'http://127.0.0.1:9980',
                    'logical_secret_id': None,
                    'wopi_host_base_url': 'http://127.0.0.1:8080',
                    'fallback_policy': 'fallback_to_minimal',
                    'allow_office_edit': True,
                    'allow_office_present': True,
                    'session_ttl_seconds': 600,
                }
                pol['formats']['docx']['allow_edit'] = True
                rt.preview_service.put_preview_policy(
                    tenant_id='acme',
                    principal_id='alice',
                    payload={'expected_version': cur['scope_version'], 'policy': pol},
                )

                desc = rt.preview_service.resolve_preview(
                    tenant_id='acme',
                    principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': sess_id, 'path': '/w/doc.docx'},
                )
                osess = rt.preview_service.office_sessions.create_office_session(
                    tenant_id='acme',
                    principal_id='alice',
                    descriptor_id=desc['descriptor_id'],
                    mode='edit',
                )
                sid = osess['session_id']
                tok = osess['access_token']

                # 1. ASGI 3.0 check
                asgi = MultiTenantAsgiAdapter(rt)
                r_info = asgi.handle_request(
                    HttpAdapterRequest(
                        method='GET',
                        path=f'/v1/office/wopi/files/{sid}?access_token={tok}',
                    )
                )
                self.assertEqual(r_info.status_code, 200)
                self.assertEqual(json.loads(r_info.body)['BaseFileName'], 'doc.docx')

                r_file = asgi.handle_request(
                    HttpAdapterRequest(
                        method='GET',
                        path=f'/v1/office/wopi/files/{sid}/contents?access_token={tok}',
                    )
                )
                self.assertEqual(r_file.status_code, 200)
                self.assertEqual(r_file.body, docx_bytes)

                # 2. Native HTTP server check
                handler_cls = _make_multitenant_handler(rt)
                srv = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), handler_cls)
                host, port = srv.server_address[0], srv.server_address[1]
                th = threading.Thread(target=srv.serve_forever, daemon=True)
                th.start()
                try:
                    base = f'http://{host}:{port}'
                    with urlrequest.urlopen(f'{base}/v1/office/wopi/files/{sid}?access_token={tok}', timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        self.assertEqual(json.loads(resp.read())['BaseFileName'], 'doc.docx')

                    # LOCK over Native HTTP
                    lock_req = urlrequest.Request(
                        f'{base}/v1/office/wopi/files/{sid}?access_token={tok}',
                        method='POST',
                        headers={'X-WOPI-Override': 'LOCK', 'X-WOPI-Lock': 'native-lock-1'},
                        data=b'',
                    )
                    with urlrequest.urlopen(lock_req, timeout=5) as resp:
                        self.assertEqual(resp.status, 200)

                    # Conflicting LOCK over Native HTTP -> 409 with X-WOPI-Lock header
                    bad_lock = urlrequest.Request(
                        f'{base}/v1/office/wopi/files/{sid}?access_token={tok}',
                        method='POST',
                        headers={'X-WOPI-Override': 'LOCK', 'X-WOPI-Lock': 'native-lock-2'},
                        data=b'',
                    )
                    with self.assertRaises(urlerror.HTTPError) as cm_409:
                        urlrequest.urlopen(bad_lock, timeout=5)
                    self.assertEqual(cm_409.exception.code, 409)
                    self.assertEqual(cm_409.exception.headers.get('X-WOPI-Lock'), 'native-lock-1')
                    cm_409.exception.close()
                finally:
                    srv.shutdown()
                    srv.server_close()
            finally:
                rt.close()

    def test_poppler_exact_crop_args_removes_libreoffice_1px_overhang(self) -> None:
        from veronica.preview_worker_service import _poppler_exact_crop_args

        # 16:9 PPTX exported by LibreOffice: 960.009 x 540 pts -> 1920.018 x 1080 px at 144 DPI
        lo_info = (
            b'Pages:           2\n'
            b'Page    1 size:  960.009 x 540 pts\n'
            b'Page    1 rot:   0\n'
            b'Page    2 size:  960.009 x 540 pts\n'
            b'Page    2 rot:   0\n'
        )
        self.assertEqual(
            _poppler_exact_crop_args(lo_info, render_pages=2, dpi=144),
            ['-x', '0', '-y', '0', '-W', '1920', '-H', '1080'],
        )

        # Exact integer A4 PDF -> untouched
        a4_info = (
            b'Pages:           2\n'
            b'Page    1 size:  595 x 842 pts (A4)\n'
            b'Page    1 rot:   0\n'
            b'Page    2 size:  595 x 842 pts (A4)\n'
            b'Page    2 rot:   0\n'
        )
        self.assertEqual(_poppler_exact_crop_args(a4_info, render_pages=2, dpi=144), [])

        # Mixed page sizes -> never mis-crop
        mixed_info = (
            b'Pages:           2\n'
            b'Page    1 size:  960.009 x 540 pts\n'
            b'Page    1 rot:   0\n'
            b'Page    2 size:  595 x 842 pts\n'
            b'Page    2 rot:   0\n'
        )
        self.assertEqual(_poppler_exact_crop_args(mixed_info, render_pages=2, dpi=144), [])

        # Rotated page -> never mis-crop
        rot_info = (
            b'Pages:           1\n'
            b'Page    1 size:  960.009 x 540 pts\n'
            b'Page    1 rot:   90\n'
        )
        self.assertEqual(_poppler_exact_crop_args(rot_info, render_pages=1, dpi=144), [])


if __name__ == '__main__':
    unittest.main()
