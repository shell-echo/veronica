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

        # P1-04: ODF formats reject allow_edit=True fail-closed until full BP03R3 ODF scanner lands
        from veronica.preview_contract import FormatPolicyRule
        with self.assertRaises(PreviewContractError):
            FormatPolicyRule.from_payload({'allow_preview': True, 'allow_edit': True, 'allow_download': True}, fmt='odt')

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
