"""Unit tests for the Professional Office Suite preset, UI theming, and enforced share watermarks."""

from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from unittest.mock import patch

from veronica.adapters.office_engine_boundary import (
    CollaboraWopiEngineAdapter,
    OfficeEngineError,
    OnlyOfficeDocsEngineAdapter,
)
from veronica.preview_contract import (
    OfficeEngineConfig,
    PreviewSource,
    TenantPreviewPolicy,
    build_office_suite_product_preset,
)
from veronica.preview_service import PreviewForbiddenError, PreviewService, SourceSnapshot
from veronica.preview_share_service import PreviewShareService
from tests.unit.test_preview_office_and_formats import _make_minimal_docx, _make_minimal_pptx
from tests.unit.test_presentation_scene import _make_minimal_xlsx


class ProfessionalOfficeSuiteTests(unittest.TestCase):
    def test_product_preset_keeps_default_policy_fail_closed_and_enables_office_suite(self) -> None:
        default_pol = TenantPreviewPolicy.default()
        self.assertFalse(default_pol.allow_external_share)
        self.assertFalse(default_pol.allow_public_link_share)
        self.assertFalse(default_pol.rule_for('docx').allow_edit)
        self.assertFalse(default_pol.rule_for('pptx').allow_edit)
        self.assertFalse(default_pol.rule_for('xlsx').allow_edit)

        preset = build_office_suite_product_preset(
            endpoint_url='http://127.0.0.1:9980',
            public_frame_origin='http://localhost:9980',
            wopi_host_base_url='http://host.docker.internal:8080',
        )
        pol = TenantPreviewPolicy.from_payload(preset)
        self.assertTrue(pol.allow_external_share)
        self.assertTrue(pol.allow_public_link_share)
        self.assertFalse(pol.allow_share_download)
        self.assertTrue(pol.watermark.enabled)
        self.assertTrue(pol.watermark.apply_to_share)
        self.assertTrue(pol.watermark.enforced)
        self.assertEqual(pol.watermark.mode, 'server_rasterized')
        self.assertEqual(pol.office_engine.provider, 'collabora_wopi')
        self.assertTrue(pol.office_engine.allow_office_edit)
        self.assertTrue(pol.office_engine.allow_office_present)
        for fmt in ('docx', 'pptx', 'xlsx'):
            self.assertTrue(pol.rule_for(fmt).allow_preview)
            self.assertTrue(pol.rule_for(fmt).allow_edit)

    def test_collabora_edit_requires_edit_action_when_discovery_present_and_uses_tabbed_theme(self) -> None:
        adapter = CollaboraWopiEngineAdapter()
        cfg = OfficeEngineConfig.from_payload(
            {
                'provider': 'collabora_wopi',
                'endpoint_url': 'http://127.0.0.1:9980',
                'public_frame_origin': 'http://localhost:9980',
                'allow_office_edit': True,
            }
        )
        # If discovery returned only 'view' for pptx, requesting 'edit' must fail closed!
        with patch.object(adapter, '_fetch_discovery_actions', return_value={('pptx', 'view'): 'http://127.0.0.1:9980/browser/dist/cool.html'}):
            with self.assertRaises(OfficeEngineError) as cm:
                adapter.build_session_launch(
                    config=cfg,
                    session_id='osess_1',
                    access_token='voff_tok',
                    access_token_ttl_ms=1000,
                    filename='deck.pptx',
                    fmt='pptx',
                    mode='edit',
                    can_edit=True,
                    can_present=True,
                    can_download=True,
                    wopi_host_base_url='http://host.docker.internal:8080',
                    principal_label='alice',
                    secret_resolver=lambda _: None,
                    theme='dark',
                    ui_mode='tabbed',
                )
            self.assertEqual(cm.exception.code, 'wopi-discovery-edit-action-unsupported')

        # With valid edit action, ui_defaults carries UIMode=tabbed and Veronica dark Zinc CSS vars
        with patch.object(adapter, '_fetch_discovery_actions', return_value={('pptx', 'edit'): 'http://127.0.0.1:9980/browser/dist/cool.html'}):
            launch = adapter.build_session_launch(
                config=cfg,
                session_id='osess_2',
                access_token='voff_tok',
                access_token_ttl_ms=1000,
                filename='deck.pptx',
                fmt='pptx',
                mode='edit',
                can_edit=True,
                can_present=True,
                can_download=True,
                wopi_host_base_url='http://host.docker.internal:8080',
                principal_label='alice',
                secret_resolver=lambda _: None,
                theme='dark',
                ui_mode='tabbed',
            )
            self.assertIn('UIMode=tabbed', launch['form_fields']['ui_defaults'])
            self.assertIn('UITheme=dark', launch['form_fields']['ui_defaults'])
            self.assertIn('SavedUIState=false', launch['form_fields']['ui_defaults'])
            self.assertIn('--color-main-background=#09090b;', launch['form_fields']['css_variables'])
            self.assertIn('v_doctype=presentation', launch['launch_url'])

        # Spreadsheets advertise v_doctype=spreadsheet so Dark Mode renders dark sheet canvas natively
        with patch.object(adapter, '_fetch_discovery_actions', return_value={('xlsx', 'view'): 'http://127.0.0.1:9980/browser/dist/cool.html'}):
            xlsx_launch = adapter.build_session_launch(
                config=cfg,
                session_id='osess_3',
                access_token='voff_tok',
                access_token_ttl_ms=1000,
                filename='budget.xlsx',
                fmt='xlsx',
                mode='view',
                can_edit=True,
                can_present=False,
                can_download=True,
                wopi_host_base_url='http://host.docker.internal:8080',
                principal_label='alice',
                secret_resolver=lambda _: None,
                theme='dark',
                ui_mode='compact',
            )
            self.assertIn('v_doctype=spreadsheet', xlsx_launch['launch_url'])

    def test_onlyoffice_launch_includes_veronica_theme_and_compact_customization(self) -> None:
        adapter = OnlyOfficeDocsEngineAdapter()
        cfg = OfficeEngineConfig.from_payload(
            {
                'provider': 'onlyoffice',
                'endpoint_url': 'http://127.0.0.1:9981',
                'public_frame_origin': 'http://localhost:9981',
                'logical_secret_id': 'sec_oo',
                'allow_office_edit': True,
            }
        )
        launch = adapter.build_session_launch(
            config=cfg,
            session_id='osess_oo',
            access_token='voff_tok',
            access_token_ttl_ms=1000,
            filename='sheet.xlsx',
            fmt='xlsx',
            mode='edit',
            can_edit=True,
            can_present=False,
            can_download=True,
            wopi_host_base_url='http://host.docker.internal:8080',
            principal_label='alice',
            secret_resolver=lambda _: 'veronica-test-onlyoffice-secret-32bytes!',
            theme='dark',
            ui_mode='tabbed',
        )
        cust = launch['config']['editorConfig']['customization']
        self.assertEqual(cust['uiTheme'], 'theme-dark')
        self.assertTrue(cust['compactHeader'])
        self.assertTrue(cust['toolbarHideFileName'])
        self.assertFalse(cust['about'])
        self.assertEqual(launch['config']['editorConfig']['lang'], 'zh-CN')

    def test_enforced_server_rasterized_watermark_blocks_unwatermarked_share_json_exits(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        files = {
            '/workspace/report.docx': _make_minimal_docx('Confidential Plan'),
            '/workspace/budget.xlsx': _make_minimal_xlsx(),
            '/workspace/deck.pptx': _make_minimal_pptx([{'title': 'Confidential Slide', 'body': 'Secret'}]),
        }

        def _sbx_resolve(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes=None):
            raw = files[path]
            digest = hashlib.sha256(raw).hexdigest()
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename=os.path.basename(path),
                declared_mime=None,
                byte_length=len(raw),
                version_token=f'sbx:{digest[:32]}:{len(raw)}',
                sha256=digest,
                raw_bytes=raw,
                immutable_source=False,
                supports_in_place_write=True,
            )

        svc = PreviewService(
            data_dir=tmp.name,
            sandbox_resolver=_sbx_resolve,
        )
        self.addCleanup(svc.close)
        shares = PreviewShareService(svc)

        preset = build_office_suite_product_preset(watermark_mode='server_rasterized')
        svc.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': 0, 'policy': preset, 'reason': 'enforced-wm-test'},
        )
        share = shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'session_id': 's1',
                'title': 'Confidential Deck',
                'visibility': 'public_link',
                'ttl_seconds': 3600,
                'items': [
                    {'kind': 'sandbox_file', 'session_id': 's1', 'path': '/workspace/report.docx'},
                    {'kind': 'sandbox_file', 'session_id': 's1', 'path': '/workspace/budget.xlsx'},
                    {'kind': 'sandbox_file', 'session_id': 's1', 'path': '/workspace/deck.pptx'},
                ],
            },
        )
        token = share['share_token']
        view = shares.get_public_share_view(token=token)
        items = {it['filename']: it['item_id'] for it in view['items']}

        # Without rasterized pages, raw unwatermarked JSON text page, XLSX sheet JSON, and PPTX scene MUST fail closed!
        with self.assertRaises(PreviewForbiddenError) as cm_doc:
            shares.get_shared_item_page(token=token, item_id=items['report.docx'], page_index=1)
        self.assertIn('server-watermark', str(cm_doc.exception))

        with self.assertRaises(PreviewForbiddenError) as cm_xlsx:
            shares.get_shared_item_sheet(token=token, item_id=items['budget.xlsx'], sheet_index=0)
        self.assertIn('server-watermark', str(cm_xlsx.exception))

        with self.assertRaises(PreviewForbiddenError) as cm_pptx:
            shares.get_shared_presentation_scene(token=token, item_id=items['deck.pptx'])
        self.assertIn('server-watermark', str(cm_pptx.exception))

    def test_collabora_omitted_ui_mode_defaults_to_tabbed_on_edit_and_compact_on_view(self) -> None:
        from veronica.adapters.office_engine_boundary import _COLLABORA_THEME_CSS_VARS

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        raw = _make_minimal_xlsx()
        digest = hashlib.sha256(raw).hexdigest()

        def _sbx_resolve(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes=None):
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename=os.path.basename(path),
                declared_mime=None,
                byte_length=len(raw),
                version_token=f'sbx:{digest[:32]}:{len(raw)}',
                sha256=digest,
                raw_bytes=raw,
                immutable_source=False,
                supports_in_place_write=True,
            )

        svc = PreviewService(data_dir=tmp.name, sandbox_resolver=_sbx_resolve)
        self.addCleanup(svc.close)
        preset = build_office_suite_product_preset(
            endpoint_url='http://127.0.0.1:9980',
            public_frame_origin='http://localhost:9980',
            wopi_host_base_url='http://host.docker.internal:8080',
        )
        svc.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': 0, 'policy': preset, 'reason': 'ui-mode-test'},
        )
        desc = svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/m.xlsx'},
        )
        desc_id = desc['descriptor_id']

        with patch.object(
            CollaboraWopiEngineAdapter,
            '_fetch_discovery_actions',
            return_value={
                ('xlsx', 'edit'): 'http://127.0.0.1:9980/browser/dist/cool.html',
                ('xlsx', 'view'): 'http://127.0.0.1:9980/browser/dist/cool.html',
            },
        ):
            edit_sess = svc.office_sessions.create_office_session(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc_id,
                mode='edit',
                ui_mode=None,
                theme='dark',
            )
            self.assertIn('UIMode=tabbed', edit_sess['form_fields']['ui_defaults'])
            self.assertNotIn('darkTheme=', edit_sess['launch_url'])

            view_sess = svc.office_sessions.create_office_session(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc_id,
                mode='view',
                ui_mode=None,
                theme='dark',
            )
            self.assertIn('UIMode=compact', view_sess['form_fields']['ui_defaults'])

            compact_edit = svc.office_sessions.create_office_session(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc_id,
                mode='edit',
                ui_mode='compact',
                theme='light',
            )
            self.assertIn('UIMode=compact', compact_edit['form_fields']['ui_defaults'])

            # CheckFileInfo propagates PostMessageOrigin from STUDIO_SITE_ORIGIN when set (P1-03)
            with patch.dict(os.environ, {'STUDIO_SITE_ORIGIN': 'https://studio.veronica.test:30443'}, clear=False):
                os.environ.pop('VERONICA_OFFICE_POSTMESSAGE_ORIGIN', None)
                info = svc.office_sessions.wopi_check_file_info(
                    session_id=edit_sess['session_id'],
                    access_token=edit_sess['access_token'],
                )
                self.assertEqual(info.get('PostMessageOrigin'), 'https://studio.veronica.test:30443')

        # Dark theme tokens in CSS match Python single source 1:1 and Excel gridlines exceed 3.0:1 contrast
        css_path = os.path.join(os.path.dirname(__file__), '..', '..', 'deploy', 'office', 'veronica-collabora-theme.css')
        with open(css_path, 'r', encoding='utf-8') as fh:
            css_text = fh.read()
        for entry in _COLLABORA_THEME_CSS_VARS['dark'].split(';'):
            entry = entry.strip()
            if not entry or '=' not in entry:
                continue
            k, v = entry.split('=', 1)
            self.assertIn(f'{k.strip()}: {v.strip()};', css_text, f'dark token mismatch for {k}')

        def _contrast(h1: str, h2: str) -> float:
            def _lum(hx: str) -> float:
                r, g, b = (int(hx[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
                lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
                return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
            l1, l2 = sorted((_lum(h1), _lum(h2)), reverse=True)
            return (l1 + 0.05) / (l2 + 0.05)

        self.assertGreaterEqual(_contrast('#8c929d', '#ffffff'), 3.0)
        self.assertGreaterEqual(_contrast('#71717a', '#141417'), 3.0)

    def test_slide_render_worker_rejects_symlinks_and_oversized_inputs(self) -> None:
        from veronica.adapters import slide_render_worker

        with tempfile.TemporaryDirectory() as tmp:
            real_f = os.path.join(tmp, 'deck.pptx')
            with open(real_f, 'wb') as fh:
                fh.write(b'PK\x03\x04' + b'x' * 64)
            self.assertEqual(len(slide_render_worker._read_regular_bounded(real_f)), 68)
            with patch.object(slide_render_worker, 'MAX_DECK_BYTES', 16):
                with self.assertRaises(ValueError):
                    slide_render_worker._read_regular_bounded(real_f)
            link_f = os.path.join(tmp, 'link.pptx')
            os.symlink(real_f, link_f)
            with self.assertRaises(OSError):
                slide_render_worker._read_regular_bounded(link_f)

    def test_ooxml_jpeg_validator_allows_docx_trailing_nul_pad_but_rejects_polyglot(self) -> None:
        from veronica.adapters.artifact_scan_boundary import _valid_jpeg_stdlib

        # Minimal structurally valid 1x1 JPEG stream (SOI + APP0 JFIF + DQT + SOF0 + DHT + SOS + scan + EOI)
        minimal_jpg = (
            b'\xff\xd8'
            b'\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00'
            b'\xff\xdb\x00\x04\x00\x01'
            b'\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00'
            b'\xff\xc4\x00\x04\x00\x00'
            b'\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00'
            b'\x00\xff\xd9'
        )
        self.assertTrue(_valid_jpeg_stdlib(minimal_jpg, allow_standard_meta=True))
        # python-docx 1.1.2 default docProps/thumbnail.jpeg ends with 1 trailing NUL byte after FFD9
        self.assertTrue(_valid_jpeg_stdlib(minimal_jpg + b'\x00', allow_standard_meta=True))
        self.assertFalse(_valid_jpeg_stdlib(minimal_jpg + b'\x00', allow_standard_meta=False))
        # Polyglot / trailing non-zero payload or >2 NUL bytes MUST still fail closed!
        self.assertFalse(_valid_jpeg_stdlib(minimal_jpg + b'PK\x03\x04', allow_standard_meta=True))
        self.assertFalse(_valid_jpeg_stdlib(minimal_jpg + b'\x00\x00\x00', allow_standard_meta=True))

    def test_compose_collabora_theme_suffix_matches_css_js_content_digest(self) -> None:
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        h = hashlib.sha256()
        for rel in ('deploy/office/veronica-collabora-theme.css', 'deploy/office/veronica-collabora-branding.js'):
            with open(os.path.join(root, rel), 'rb') as fh:
                h.update(fh.read())
        expected_suffix = f'vrn{h.hexdigest()[:8]}'
        for compose_rel in ('deploy/compose/preview-isolated.yaml', 'deploy/compose/preview-production.yaml'):
            with open(os.path.join(root, compose_rel), 'r', encoding='utf-8') as fh:
                txt = fh.read()
            self.assertIn(f'COLLABORA_THEME_SUFFIX:-{expected_suffix}', txt, f'stale theme suffix in {compose_rel}')


if __name__ == '__main__':
    unittest.main()
