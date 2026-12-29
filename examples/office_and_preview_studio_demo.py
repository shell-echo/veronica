"""Self-contained zero-dependency demo: Office Studio theming, minimal-start sandbox plugin & governed preview/share.

Run from the repository root with Python 3.14+:

    PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/office_and_preview_studio_demo.py
"""

from __future__ import annotations

import hashlib
import io
import json
import pathlib
import tempfile
import urllib.parse
import zipfile
from unittest.mock import patch

from veronica.adapters.office_engine_boundary import CollaboraWopiEngineAdapter
from veronica.preview_contract import (
    OfficeEngineConfig,
    PreviewSource,
    TenantPreviewPolicy,
    build_office_suite_product_preset,
)
from veronica.preview_service import PreviewService, SourceSnapshot
from veronica.preview_share_service import PreviewShareService


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def _make_minimal_docx(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'word/document.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f'<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>',
        )
    return buf.getvalue()


def _make_minimal_xlsx() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'xl/workbook.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Summary" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        zf.writestr(
            'xl/_rels/workbook.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'xl/worksheets/sheet1.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Quarter</t></is></c>'
            '<c r="B1" t="inlineStr"><is><t>Revenue</t></is></c></row>'
            '<row r="2"><c r="A2" t="inlineStr"><is><t>Q1</t></is></c>'
            '<c r="B2"><v>1950</v></c></row></sheetData></worksheet>',
        )
    return buf.getvalue()


def main() -> None:
    print('=== 1. Inspect On-Demand Composable `office` Sandbox Capability Plugin ===')
    cap_path = REPO_ROOT / 'deploy' / 'sandbox' / 'plugins' / 'office' / 'capability.yaml'
    cap_text = cap_path.read_text(encoding='utf-8')
    assert 'default_enabled: false' in cap_text
    assert 'warm_min_ready: 0' in cap_text
    assert 'idle_detach_ttl_seconds: 600' in cap_text
    print('Plugin manifest verified: id=office default_enabled=false warm_min_ready=0 idle_detach_ttl=600s')

    print('\n=== 2. Verify Fail-Closed Default Policy vs Office Studio Product Preset ===')
    default_pol = TenantPreviewPolicy.default()
    assert not default_pol.allow_external_share
    assert not default_pol.rule_for('xlsx').allow_edit
    preset_payload = build_office_suite_product_preset(
        endpoint_url='http://127.0.0.1:9980',
        public_frame_origin='http://localhost:9980',
        wopi_host_base_url='http://host.docker.internal:8080',
    )
    office_pol = TenantPreviewPolicy.from_payload(preset_payload)
    print(
        'Preset policy:',
        json.dumps(
            {
                'provider': office_pol.office_engine.provider,
                'allow_office_edit': office_pol.office_engine.allow_office_edit,
                'allow_external_share': office_pol.allow_external_share,
                'allow_share_download': office_pol.allow_share_download,
                'watermark_mode': office_pol.watermark.mode,
                'watermark_enforced': office_pol.watermark.enforced,
            }
        ),
    )

    print('\n=== 3. Collabora WOPI Launch Parameters (Doc-Type Aware Theme & Readonly Fencing) ===')
    adapter = CollaboraWopiEngineAdapter()
    cfg = OfficeEngineConfig.from_payload(
        {
            'provider': 'collabora_wopi',
            'endpoint_url': 'http://127.0.0.1:9980',
            'public_frame_origin': 'http://localhost:9980',
            'allow_office_edit': True,
            'allow_office_present': True,
        }
    )
    discovery = {
        ('xlsx', 'view'): 'http://127.0.0.1:9980/browser/dist/cool.html',
        ('xlsx', 'edit'): 'http://127.0.0.1:9980/browser/dist/cool.html',
        ('pptx', 'view'): 'http://127.0.0.1:9980/browser/dist/cool.html',
        ('docx', 'view'): 'http://127.0.0.1:9980/browser/dist/cool.html',
    }
    with patch.object(adapter, '_fetch_discovery_actions', return_value=discovery):
        for fname, fmt, mode, ui_mode, expected_doctype in (
            ('finance_2026.xlsx', 'xlsx', 'edit', 'tabbed', 'spreadsheet'),
            ('product_deck.pptx', 'pptx', 'view', 'compact', 'presentation'),
            ('annual_report.docx', 'docx', 'view', 'compact', 'text'),
        ):
            launch = adapter.build_session_launch(
                config=cfg,
                session_id=f'osess_{fmt}_{mode}',
                access_token='voff_demo_token',
                access_token_ttl_ms=600_000,
                filename=fname,
                fmt=fmt,
                mode=mode,
                can_edit=(mode == 'edit'),
                can_present=(fmt == 'pptx'),
                can_download=True,
                wopi_host_base_url='http://host.docker.internal:8080',
                principal_label='demo-user',
                secret_resolver=lambda _: None,
                theme='dark',
                ui_mode=ui_mode,
            )
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(launch['launch_url']).query)
            assert qs['v_doctype'] == [expected_doctype]
            assert qs['permission'] == ['edit' if mode == 'edit' else 'readonly']
            assert 'UITheme=dark' in launch['form_fields']['ui_defaults']
            assert 'SavedUIState=false' in launch['form_fields']['ui_defaults']
            print(
                f'  {fname:<20} mode={mode:<4} permission={qs["permission"][0]:<8} '
                f'v_doctype={qs["v_doctype"][0]:<12} ui_mode={launch["ui_mode"]}'
            )

    print('\n=== 4. Resolve Multi-Format Preview & Governed Read-Only Share Isolation ===')
    with tempfile.TemporaryDirectory() as tmpdir:
        files = {
            '/mnt/user-data/outputs/annual_report.docx': _make_minimal_docx('Veronica Enterprise Office Studio'),
            '/mnt/user-data/outputs/finance_2026.xlsx': _make_minimal_xlsx(),
        }

        def _sbx_resolve(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes=None):
            raw = files[path]
            digest = hashlib.sha256(raw).hexdigest()
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename=path.rsplit('/', 1)[-1],
                declared_mime=None,
                byte_length=len(raw),
                version_token=f'sbx:{digest[:32]}:{len(raw)}',
                sha256=digest,
                raw_bytes=raw,
                immutable_source=False,
                supports_in_place_write=True,
            )

        preview_svc = PreviewService(
            data_dir=tmpdir,
            sandbox_resolver=_sbx_resolve,
        )
        try:
            preview_svc.put_preview_policy(
                tenant_id='acme',
                principal_id='admin',
                payload={'expected_version': 0, 'policy': preset_payload, 'reason': 'office-studio-demo'},
            )
            share_svc = PreviewShareService(preview_svc)

            desc = preview_svc.resolve_preview(
                tenant_id='acme',
                principal_id='alice',
                source_payload={
                    'kind': 'sandbox_file',
                    'session_id': 'sess-demo-office',
                    'path': '/mnt/user-data/outputs/finance_2026.xlsx',
                },
            )
            assert desc['representation']['format'] == 'xlsx'
            assert desc['office_engine_provider'] == 'collabora_wopi'
            print(
                'Resolved descriptor:',
                json.dumps(
                    {
                        'format': desc['representation']['format'],
                        'office_engine_provider': desc['office_engine_provider'],
                        'edit_mode': desc['edit_capability']['edit_mode'],
                        'can_edit_in_place': desc['allowed_actions']['edit_in_place'],
                    }
                ),
            )

            created = share_svc.create_share(
                tenant_id='acme',
                principal_id='alice',
                payload={
                    'session_id': 'sess-demo-office',
                    'title': 'Q1 Revenue Review',
                    'visibility': 'public_link',
                    'ttl_seconds': 3600,
                    'allow_download': False,
                    'items': [
                        {
                            'kind': 'sandbox_file',
                            'session_id': 'sess-demo-office',
                            'path': '/mnt/user-data/outputs/annual_report.docx',
                        }
                    ],
                },
            )
            pub_view = share_svc.get_public_share_view(token=created['share_token'])
            pub_json = json.dumps(pub_view)
            assert 'sess-demo-office' not in pub_json
            assert '/mnt/user-data/outputs' not in pub_json
            first_item = pub_view['items'][0]
            shared_desc = share_svc.get_shared_item_descriptor(
                token=created['share_token'],
                item_id=first_item['item_id'],
            )
            shared_json = json.dumps(shared_desc)
            assert 'sess-demo-office' not in shared_json
            assert '/mnt/user-data/outputs' not in shared_json
            assert shared_desc['edit_capability']['edit_mode'] == 'none'
            print(
                'Governed public share verified:',
                json.dumps(
                    {
                        'share_id': pub_view['share_id'],
                        'item_filename': first_item['filename'],
                        'edit_mode': shared_desc['edit_capability']['edit_mode'],
                        'download_allowed': shared_desc['allowed_actions']['download'],
                        'watermark_enforced': shared_desc['watermark']['enforced'],
                    }
                ),
            )
        finally:
            preview_svc.close()

    print('\nDEMO_PASSED: On-demand office plugin, doc-type Collabora theming, and governed share isolation verified.')


if __name__ == '__main__':
    main()
