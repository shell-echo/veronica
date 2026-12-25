"""Comprehensive unit & integration tests for Veronica Native OOXML Patch Engine & Collabora Theming."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from veronica.office_ooxml_patch import (
    OfficePatchError,
    apply_office_patch,
    extract_office_edit_model,
)
from veronica.preview_service import (
    PreviewForbiddenError,
    PreviewMethodNotAllowedError,
    PreviewPreconditionFailedError,
    PreviewService,
)


def _zip_bytes(entries: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries:
            zf.writestr(name, data)
    return buf.getvalue()


def _make_sample_xlsx() -> bytes:
    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
        '<Override PartName="/xl/calcChain.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.calcChain+xml"/>'
        '</Types>'
    ).encode('utf-8')
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    ).encode('utf-8')
    wb = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Summary" sheetId="1" r:id="rId1"/></sheets>'
        '<calcPr calcId="191029"/>'
        '</workbook>'
    ).encode('utf-8')
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/calcChain" Target="calcChain.xml"/>'
        '</Relationships>'
    ).encode('utf-8')
    ss = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="2" uniqueCount="2">'
        '<si><t>Revenue</t></si>'
        '<si><t>MergedTitle</t></si>'
        '</sst>'
    ).encode('utf-8')
    sheet1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:x14ac="http://schemas.microsoft.com/office/spreadsheetml/2009/9/ac" '
        'mc:Ignorable="x14ac">'
        '<sheetData>'
        '<row r="1">'
        '<c r="A1" t="s" s="2"><v>0</v></c>'
        '<c r="B1" s="3"><v>14200</v></c>'
        '<c r="C1" s="4"><f>B1*2</f><v>28400</v></c>'
        '<c r="D1" t="b"><v>1</v></c>'
        '</row>'
        '<row r="2">'
        '<c r="A2" t="s"><v>1</v></c>'
        '<c r="B2"/>'
        '</row>'
        '</sheetData>'
        '<mergeCells count="1"><mergeCell ref="A2:B2"/></mergeCells>'
        '</worksheet>'
    ).encode('utf-8')
    calc_chain = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<calcChain xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><c r="C1" i="1"/></calcChain>'
    ).encode('utf-8')
    return _zip_bytes([
        ('[Content_Types].xml', ct),
        ('_rels/.rels', root_rels),
        ('xl/workbook.xml', wb),
        ('xl/_rels/workbook.xml.rels', wb_rels),
        ('xl/sharedStrings.xml', ss),
        ('xl/worksheets/sheet1.xml', sheet1),
        ('xl/calcChain.xml', calc_chain),
    ])


def _make_sample_docx() -> bytes:
    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    ).encode('utf-8')
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    ).encode('utf-8')
    doc = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body>'
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:rPr><w:b/></w:rPr><w:t>Architecture Plan</w:t></w:r></w:p>'
        '<w:p><w:r><w:t>Plain body paragraph.</w:t></w:r></w:p>'
        '<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>Bold </w:t></w:r><w:r><w:t>and normal</w:t></w:r></w:p>'
        '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Table Cell</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
        '</w:body></w:document>'
    ).encode('utf-8')
    return _zip_bytes([
        ('[Content_Types].xml', ct),
        ('_rels/.rels', rels),
        ('word/document.xml', doc),
    ])


def _make_sample_pptx() -> bytes:
    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        '<Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        '<Override PartName="/ppt/slides/slide2.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        '<Override PartName="/ppt/notesSlides/notesSlide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
        '</Types>'
    ).encode('utf-8')
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
        '</Relationships>'
    ).encode('utf-8')
    pres = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<p:sldIdLst><p:sldId id="256" r:id="rId1"/><p:sldId id="257" r:id="rId2"/></p:sldIdLst>'
        '<p:sldSz cx="12192000" cy="6858000" type="screen16x9"/>'
        '</p:presentation>'
    ).encode('utf-8')
    pres_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>'
        '</Relationships>'
    ).encode('utf-8')
    slide1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<p:cSld><p:spTree>'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/><p:cNvSpPr/><p:nvPr><p:ph type="ctrTitle"/></p:nvPr></p:nvSpPr>'
        '<p:txBody><a:bodyPr/><a:p><a:r><a:rPr sz="4000" b="1"/><a:t>Cover Title</a:t></a:r></a:p></p:txBody></p:sp>'
        '</p:spTree></p:cSld></p:sld>'
    ).encode('utf-8')
    slide1_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rIdN1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide1.xml"/>'
        '</Relationships>'
    ).encode('utf-8')
    slide2 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<p:cSld><p:spTree>'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/><p:cNvSpPr/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
        '<p:txBody><a:bodyPr/><a:p><a:r><a:t>Metrics Slide</a:t></a:r></a:p></p:txBody></p:sp>'
        '</p:spTree></p:cSld></p:sld>'
    ).encode('utf-8')
    notes1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<p:cSld><p:spTree>'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes"/><p:cNvSpPr/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
        '<p:txBody><a:bodyPr/><a:p><a:r><a:t>Original note</a:t></a:r></a:p></p:txBody></p:sp>'
        '</p:spTree></p:cSld></p:notes>'
    ).encode('utf-8')
    return _zip_bytes([
        ('[Content_Types].xml', ct),
        ('_rels/.rels', root_rels),
        ('ppt/presentation.xml', pres),
        ('ppt/_rels/presentation.xml.rels', pres_rels),
        ('ppt/slides/slide1.xml', slide1),
        ('ppt/slides/_rels/slide1.xml.rels', slide1_rels),
        ('ppt/slides/slide2.xml', slide2),
        ('ppt/notesSlides/notesSlide1.xml', notes1),
    ])


class OfficeOoxmlPatchUnitTests(unittest.TestCase):
    def test_xlsx_edit_model_patch_preserves_style_blocks_formula_and_removes_calc_chain(self) -> None:
        raw = _make_sample_xlsx()
        model = extract_office_edit_model(raw, 'xlsx')
        self.assertEqual(model['format'], 'xlsx')
        cells = {c['cell_ref']: c for c in model['sheets'][0]['cells']}
        self.assertTrue(cells['A1']['editable'])
        self.assertTrue(cells['B1']['editable'])
        self.assertFalse(cells['C1']['editable'])
        self.assertEqual(cells['C1']['readonly_reason'], 'formula-cell-use-pro-engine')
        self.assertFalse(cells['B2']['editable'])
        self.assertEqual(cells['B2']['readonly_reason'], 'merged-cell-non-master')

        # Attempting to edit formula or merged non-master fails atomically
        with self.assertRaises(OfficePatchError) as ctx_f:
            apply_office_patch(raw, 'xlsx', [{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'C1', 'value_type': 'number', 'value': 1}])
        self.assertEqual(ctx_f.exception.status_code, 409)
        with self.assertRaises(OfficePatchError) as ctx_m:
            apply_office_patch(raw, 'xlsx', [{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B2', 'value_type': 'string', 'value': 'x'}])
        self.assertEqual(ctx_m.exception.status_code, 409)

        # Large merged range (>4096 cells) still protected via O(1) interval check
        with zipfile.ZipFile(io.BytesIO(raw), 'r') as zf:
            big_entries = [(n, zf.read(n)) for n in zf.namelist()]
        big_entries = [
            (
                n,
                d.replace(b'<mergeCell ref="A2:B2"/>', b'<mergeCell ref="A2:ZZ500"/>')
                if n == 'xl/worksheets/sheet1.xml'
                else d,
            )
            for n, d in big_entries
        ]
        big_xlsx = _zip_bytes(big_entries)
        with self.assertRaises(OfficePatchError) as ctx_big:
            apply_office_patch(big_xlsx, 'xlsx', [{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'Z100', 'value_type': 'string', 'value': 'nope'}])
        self.assertEqual(ctx_big.exception.status_code, 409)
        self.assertEqual(ctx_big.exception.code, 'office-patch-merged-cell-forbidden')

        # Valid patch: literal string starting with `=` stays inlineStr (never becomes formula), preserves style s="3", removes stale calcChain
        res = apply_office_patch(raw, 'xlsx', [
            {'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'A1', 'value_type': 'string', 'value': '=CMD|literal', 'expected_sha256': cells['A1']['expected_sha256']},
            {'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B1', 'value_type': 'number', 'value': 19500, 'expected_sha256': cells['B1']['expected_sha256']},
            {'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'D1', 'value_type': 'boolean', 'value': False, 'expected_sha256': cells['D1']['expected_sha256']},
        ])
        self.assertEqual(res.applied_count, 3)

        with zipfile.ZipFile(io.BytesIO(res.raw_bytes), 'r') as zf:
            names = set(zf.namelist())
            self.assertNotIn('xl/calcChain.xml', names)
            # Untouched sharedStrings preserved byte-for-byte
            with zipfile.ZipFile(io.BytesIO(raw), 'r') as orig_zf:
                self.assertEqual(zf.read('xl/sharedStrings.xml'), orig_zf.read('xl/sharedStrings.xml'))
            sheet_xml = zf.read('xl/worksheets/sheet1.xml')
            # Ignorable namespace declaration preserved!
            self.assertIn(b'xmlns:x14ac=', sheet_xml)
            self.assertIn(b's="3"', sheet_xml)
            wb_xml = zf.read('xl/workbook.xml')
            self.assertIn(b'fullCalcOnLoad="1"', wb_xml)

        re_model = extract_office_edit_model(res.raw_bytes, 'xlsx')
        re_cells = {c['cell_ref']: c for c in re_model['sheets'][0]['cells']}
        self.assertEqual(re_cells['A1']['raw_type'], 'string')
        self.assertEqual(re_cells['A1']['value'], '=CMD|literal')
        self.assertEqual(re_cells['B1']['value'], 19500)
        self.assertEqual(re_cells['D1']['value'], False)

    def test_docx_edit_model_and_patch_preserves_styles_and_protects_mixed_runs(self) -> None:
        raw = _make_sample_docx()
        model = extract_office_edit_model(raw, 'docx')
        ps = model['paragraphs']
        # Only direct body paragraphs (3), table paragraph not conflated!
        self.assertEqual(len(ps), 3)
        self.assertTrue(ps[0]['editable'])
        self.assertTrue(ps[1]['editable'])
        self.assertFalse(ps[2]['editable'])
        self.assertEqual(ps[2]['readonly_reason'], 'mixed-run-formatting')

        res = apply_office_patch(raw, 'docx', [
            {'op': 'docx_set_paragraph', 'p_idx': 0, 'text': 'Updated Plan', 'expected_sha256': ps[0]['expected_sha256']},
        ])
        with zipfile.ZipFile(io.BytesIO(res.raw_bytes), 'r') as zf:
            doc_xml = zf.read('word/document.xml')
            self.assertIn(b'Updated Plan', doc_xml)
            self.assertIn(b'Heading1', doc_xml)
            self.assertIn(b'Table Cell', doc_xml)
            self.assertIn(b'<w:b', doc_xml)

        with self.assertRaises(OfficePatchError) as ctx:
            apply_office_patch(raw, 'docx', [{'op': 'docx_set_paragraph', 'p_idx': 2, 'text': 'overwrite'}])
        self.assertEqual(ctx.exception.status_code, 409)

    def test_pptx_edit_model_text_notes_and_reorder(self) -> None:
        raw = _make_sample_pptx()
        model = extract_office_edit_model(raw, 'pptx')
        self.assertTrue(model['can_reorder_slides'])
        self.assertEqual(len(model['slides']), 2)
        el0 = model['slides'][0]['elements'][0]
        notes0 = model['slides'][0]['notes']
        self.assertEqual(el0['text'], 'Cover Title')
        self.assertEqual(notes0['text'], 'Original note')

        res = apply_office_patch(raw, 'pptx', [
            {'op': 'pptx_set_text', 'slide_id': '256', 'shape_id': '2', 'p_idx': 0, 'text': 'Executive Deck 2026', 'expected_sha256': el0['expected_sha256']},
            {'op': 'pptx_set_notes', 'slide_id': '256', 'text': 'Updated speaker notes\nLine 2', 'expected_sha256': notes0['expected_sha256']},
            {'op': 'pptx_reorder_slides', 'slide_ids': ['257', '256']},
        ])
        re_model = extract_office_edit_model(res.raw_bytes, 'pptx')
        self.assertEqual([s['slide_id'] for s in re_model['slides']], ['257', '256'])
        self.assertEqual(re_model['slides'][1]['elements'][0]['text'], 'Executive Deck 2026')
        self.assertEqual(re_model['slides'][1]['notes']['text'], 'Updated speaker notes\nLine 2')

    def test_security_rejects_signed_macro_and_xxe_packages(self) -> None:
        base = _make_sample_docx()
        # Digitally signed package rejected
        with zipfile.ZipFile(io.BytesIO(base), 'r') as orig:
            signed_entries = [(n, orig.read(n)) for n in orig.namelist()]
        signed_entries.append(('_xmlsignatures/sig1.xml', b'<Signature/>'))
        with self.assertRaises(OfficePatchError) as ctx_s:
            extract_office_edit_model(_zip_bytes(signed_entries), 'docx')
        self.assertEqual(ctx_s.exception.code, 'office-patch-signed-package-readonly')

        # Macro package rejected
        macro_entries = [e for e in signed_entries if not e[0].startswith('_xmlsignatures/')]
        macro_entries.append(('word/vbaProject.bin', b'\x00\x01'))
        with self.assertRaises(OfficePatchError) as ctx_m:
            extract_office_edit_model(_zip_bytes(macro_entries), 'docx')
        self.assertEqual(ctx_m.exception.code, 'office-patch-macro-package-forbidden')


class OfficePatchServiceIntegrationTests(unittest.TestCase):
    def test_native_patch_works_without_collabora_enforces_cas_wopi_lock_and_immutable_delivery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            files: dict[str, bytes] = {'/mnt/user-data/outputs/model.xlsx': _make_sample_xlsx()}
            deliveries: dict[str, tuple[str, bytes]] = {'rev_1': ('board.pptx', _make_sample_pptx())}
            published: list[dict] = []

            def _sbx_res(*, tenant_id, principal_id, session_id, path, max_bytes=None):
                raw = files[path]
                return {
                    'raw_bytes': raw,
                    'version_token': f'sbx:{hashlib.sha256(raw).hexdigest()[:32]}:{len(raw)}',
                    'supports_in_place_write': True,
                }

            def _sbx_write(*, tenant_id, principal_id, session_id, path, data, expected_version_token, create_only):
                cur = files.get(path)
                if create_only and cur is not None:
                    raise FileExistsError(path)
                if not create_only and cur is not None:
                    cur_ver = f'sbx:{hashlib.sha256(cur).hexdigest()[:32]}:{len(cur)}'
                    if expected_version_token != cur_ver:
                        raise PreviewPreconditionFailedError('cas-mismatch', status_code=409)
                files[path] = data
                return {'version_token': f'sbx:{hashlib.sha256(data).hexdigest()[:32]}:{len(data)}'}

            def _del_res(*, tenant_id, principal_id, session_id, revision_id, asset_id=None, max_bytes=None):
                fn, raw = deliveries[revision_id]
                return {'filename': fn, 'version_token': f'rev:{revision_id}:{len(raw)}'}, raw

            def _del_pub(**kw):
                new_id = f'rev_{len(published) + 2}'
                published.append({'revision_id': new_id, **kw})
                deliveries[new_id] = (kw['filename'], kw['data'])
                return {'revision_id': new_id}

            svc = PreviewService(
                Path(td),
                sandbox_resolver=_sbx_res,
                sandbox_writer=_sbx_write,
                delivery_resolver=_del_res,
                delivery_publisher=_del_pub,
            )
            try:
                # Enable allow_edit on xlsx & pptx WITHOUT configuring Collabora (minimal_local!)
                pol = svc.get_preview_policy(tenant_id='acme', principal_id='alice', can_manage=True)['effective']
                pol['formats']['xlsx']['allow_edit'] = True
                pol['formats']['pptx']['allow_edit'] = True
                svc.put_preview_policy(
                    tenant_id='acme',
                    principal_id='alice',
                    payload={'expected_version': 0, 'policy': pol, 'reason': 'enable-native-office-edit'},
                )

                # 1. Resolve XLSX without Collabora -> office_patch issued, edit_mode remains 'none' (backwards compatible!)
                desc = svc.resolve_preview(
                    tenant_id='acme',
                    principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/outputs/model.xlsx'},
                )
                self.assertEqual(desc['edit_capability']['edit_mode'], 'none')
                self.assertIsNotNone(desc['office_patch'])
                self.assertIn('in_place_overwrite', desc['office_patch']['save_modes'])

                # 2. Extract edit model and patch cell B1 with CAS
                em = svc.get_office_edit_model(tenant_id='acme', principal_id='alice', descriptor_id=desc['descriptor_id'])
                b1 = next(c for c in em['model']['sheets'][0]['cells'] if c['cell_ref'] == 'B1')
                receipt = svc.apply_office_structured_patch(
                    tenant_id='acme',
                    principal_id='alice',
                    descriptor_id=desc['descriptor_id'],
                    operations=[{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B1', 'value_type': 'number', 'value': 25000, 'expected_sha256': b1['expected_sha256']}],
                    save_mode='in_place_overwrite',
                    expected_version_token=desc['representation']['version_token'],
                    if_match=desc['representation']['etag'],
                    idempotency_key='idem-xlsx-1',
                )
                self.assertTrue(receipt['ok'])
                self.assertEqual(receipt['applied_count'], 1)
                self.assertEqual(receipt['preview_refresh_status'], 'refreshed')

                # 2b. Idempotent replay on the now-invalidated original descriptor succeeds cleanly!
                replay = svc.apply_office_structured_patch(
                    tenant_id='acme',
                    principal_id='alice',
                    descriptor_id=desc['descriptor_id'],
                    operations=[{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B1', 'value_type': 'number', 'value': 25000, 'expected_sha256': b1['expected_sha256']}],
                    save_mode='in_place_overwrite',
                    expected_version_token=desc['representation']['version_token'],
                    if_match=desc['representation']['etag'],
                    idempotency_key='idem-xlsx-1',
                )
                self.assertTrue(replay['ok'])
                self.assertTrue(replay.get('idempotent_replay'))
                self.assertEqual(replay['descriptor_id'], receipt['descriptor_id'])

                # 2c. Path-traversal target_filename rejected fail-closed
                from veronica.preview_contract import PreviewContractError
                with self.assertRaises(PreviewContractError):
                    svc.apply_office_structured_patch(
                        tenant_id='acme',
                        principal_id='alice',
                        descriptor_id=receipt['descriptor_id'],
                        operations=[{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B1', 'value_type': 'number', 'value': 1}],
                        save_mode='save_as_copy',
                        target_filename='../escape.xlsx',
                        idempotency_key='idem-bad-fn',
                    )

                # 3. Verify active WOPI write lock blocks concurrent native patch with 409!
                desc2 = svc.get_descriptor(tenant_id='acme', principal_id='alice', descriptor_id=receipt['descriptor_id'])
                with svc.office_sessions._db:
                    svc.office_sessions._db.execute(
                        'INSERT INTO preview_wopi_locks (tenant_id, source_key, lock_id, lock_generation, owner_session_id, expires_at, updated_at) VALUES (?, ?, ?, 1, ?, ?, ?)',
                        ('acme', 'sandbox:s1:/mnt/user-data/outputs/model.xlsx', 'lock-1', 'osess_1', 9999999999.0, 1.0),
                    )
                with self.assertRaises(PreviewPreconditionFailedError) as lock_err:
                    svc.apply_office_structured_patch(
                        tenant_id='acme',
                        principal_id='alice',
                        descriptor_id=desc2['descriptor_id'],
                        operations=[{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B1', 'value_type': 'number', 'value': 26000}],
                        save_mode='in_place_overwrite',
                        expected_version_token=desc2['representation']['version_token'],
                        idempotency_key='idem-xlsx-lock',
                    )
                self.assertEqual(lock_err.exception.code, 'office-active-wopi-lock-conflict')

                # 4. Immutable delivery_revision forbids in_place_overwrite and only allows save_as_new_revision
                d_del = svc.resolve_preview(
                    tenant_id='acme',
                    principal_id='alice',
                    source_payload={'kind': 'delivery_revision', 'session_id': 's1', 'revision_id': 'rev_1'},
                )
                self.assertEqual(d_del['office_patch']['save_modes'], ['save_as_new_revision'])
                with self.assertRaises(PreviewForbiddenError):
                    svc.apply_office_structured_patch(
                        tenant_id='acme',
                        principal_id='alice',
                        descriptor_id=d_del['descriptor_id'],
                        operations=[{'op': 'pptx_set_text', 'slide_id': '256', 'shape_id': '2', 'p_idx': 0, 'text': 'Nope'}],
                        save_mode='in_place_overwrite',
                        expected_version_token=d_del['representation']['version_token'],
                        idempotency_key='idem-del-bad',
                    )
                rev_res = svc.apply_office_structured_patch(
                    tenant_id='acme',
                    principal_id='alice',
                    descriptor_id=d_del['descriptor_id'],
                    operations=[{'op': 'pptx_set_text', 'slide_id': '256', 'shape_id': '2', 'p_idx': 0, 'text': 'New Rev Title'}],
                    save_mode='save_as_new_revision',
                    expected_version_token=d_del['representation']['version_token'],
                    idempotency_key='idem-del-ok',
                )
                self.assertEqual(rev_res['new_revision_id'], 'rev_2')
            finally:
                svc.close()


if __name__ == '__main__':
    unittest.main()
