"""Wave 1 remediation regression tests (P0-04, P0-05, P0-08, P0-09, P0-11, P0-12, P1-06, P1-21, P2-04)."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib

from veronica.adapters.artifact_scan_boundary import inspect_content
from veronica.adapters.control_plane_boundary import (
    ControlPlaneConflictError,
    SqliteControlPlaneStore,
)
from veronica.adapters.document_conversion_boundary import _extract as extract_doc_text
from veronica.adapters.rbac_boundary import StaticPlatformAdminPolicy, StaticTenantRbacPolicy
from veronica.adapters.sandbox_boundary import SandboxObservationPort, SandboxProviderPort
from veronica.adapters.sandbox_state_store import SqliteSandboxStateStore
from veronica.adapters.storage_backends import ObjectStorageAdapter
from veronica.container_verifier import validate_k8s_preview_contracts
from veronica.office_ooxml_patch import (
    OfficePatchError,
    apply_office_patch,
    extract_office_edit_model,
)
from veronica.preview_contract import (
    HARD_MAX_INLINE_BYTES,
    PreviewSource,
    SourceSnapshot,
    StorageConnectionSpec,
    StreamedSourceHandle,
)
from veronica.preview_formats import (
    inspect_zip_office,
    inspect_zip_office_file,
)
from veronica.preview_service import PreviewForbiddenError, PreviewService
from veronica.preview_share_service import PreviewShareService
from veronica.safe_archive import (
    ArchiveLimits,
    SafeArchiveError,
    SafeXmlError,
    SafeZipArchive,
    decode_xml_bytes_strict,
    parse_xml_strict,
)
from veronica.tenant_runtime import MultiTenantPlatformRuntime


REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_minimal_xlsx(cell_a1: str = 'hello', cell_b1_num: str = '100') -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'xl/workbook.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets>'
            '</workbook>',
        )
        zf.writestr(
            'xl/_rels/workbook.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'xl/worksheets/sheet1.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData>'
            f'<row r="1"><c r="A1" t="inlineStr"><is><t>{cell_a1}</t></is></c>'
            f'<c r="B1"><v>{cell_b1_num}</v></c></row>'
            '</sheetData>'
            '</worksheet>',
        )
    return buf.getvalue()


def _make_zip_bomb(uncompressed_bytes: int = 2 * 1024 * 1024) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('[Content_Types].xml', '<Types/>')
        zf.writestr('_rels/.rels', '<Relationships/>')
        zf.writestr(
            'xl/_rels/workbook.xml.rels',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Target="worksheets/sheet1.xml" TargetMode="Internal"/>'
            '</Relationships>',
        )
        zf.writestr(
            'xl/workbook.xml',
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets>'
            '</workbook>',
        )
        zf.writestr('xl/worksheets/sheet1.xml', b'A' * uncompressed_bytes)
    return buf.getvalue()


def _make_spoofed_file_size_zip() -> bytes:
    buf = io.BytesIO()
    payload = b'<root>' + (b'x' * 5000) + b'</root>'
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('doc.xml', payload)
    raw = bytearray(buf.getvalue())
    # Patch uncompressed size in LFH (offset 22) and CD entry to 10 bytes (keeping CRC/comp_size)
    struct.pack_into('<I', raw, 22, 10)
    cd_pos = raw.find(b'PK\x01\x02')
    struct.pack_into('<I', raw, cd_pos + 24, 10)
    return bytes(raw)


def _make_overlapping_zip() -> bytes:
    # Two central directory entries pointing to the exact same local header offset 0
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('a.xml', b'<a/>')
    raw = bytearray(buf.getvalue())
    cd_pos = raw.find(b'PK\x01\x02')
    eocd_pos = raw.find(b'PK\x05\x06')
    cd_entry = bytes(raw[cd_pos:eocd_pos])
    # Duplicate the CD entry with a different filename of same length (`b.xml`) at offset 0
    cd_entry_2 = bytearray(cd_entry)
    cd_entry_2[46:51] = b'b.xml'
    new_cd = cd_entry + bytes(cd_entry_2)
    # Build new EOCD
    new_eocd = struct.pack('<4sHHHHIIH', b'PK\x05\x06', 0, 0, 2, 2, len(new_cd), cd_pos, 0)
    return bytes(raw[:cd_pos]) + new_cd + new_eocd


class TestWave1K8sPreviewAndDockerContracts(unittest.TestCase):
    def test_k8s_preview_contracts_and_renderer_pass_and_tamper_fails_closed(self) -> None:
        report = validate_k8s_preview_contracts(REPO_ROOT)
        self.assertTrue(report['verified'])
        self.assertEqual(report['preview_workloads_verified'], 3)
        self.assertTrue(report['worker_headless_service_verified'])
        self.assertTrue(report['shared_rwx_pvc_verified'])

        proc = subprocess.run(
            [sys.executable, '-B', str(REPO_ROOT / 'deploy' / 'k8s-preview' / 'render_preview_manifests.py')],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        rendered = proc.stdout
        self.assertIn('claimName: veronica-shared-preview-pvc', rendered)
        self.assertIn('mountPath: /tmp', rendered)
        self.assertIn('name: veronica-preview-worker-headless', rendered)
        self.assertIn('clusterIP: None', rendered)
        self.assertNotIn('veronica-control', rendered)

        # Tamper test: reintroducing legacy label `veronica-control` must fail closed
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel in ('deploy/k8s', 'deploy/k8s-preview', 'deploy/docker', 'deploy/compose'):
                shutil.copytree(REPO_ROOT / rel, root / rel)
            (root / 'apps' / 'web').mkdir(parents=True)
            shutil.copy2(REPO_ROOT / 'apps' / 'web' / 'Dockerfile', root / 'apps' / 'web' / 'Dockerfile')

            stack_p = root / 'deploy' / 'k8s-preview' / 'preview-stack.yaml'
            stack_p.write_text(stack_p.read_text(encoding='utf-8').replace('veronica-a3', 'veronica-control', 1), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-preview-legacy-control-label-forbidden'):
                validate_k8s_preview_contracts(root)

            # Missing public copy in apps/web/Dockerfile fails closed
            shutil.copy2(REPO_ROOT / 'deploy' / 'k8s-preview' / 'preview-stack.yaml', stack_p)
            wdf = root / 'apps' / 'web' / 'Dockerfile'
            wdf.write_text(wdf.read_text(encoding='utf-8').replace('COPY --from=builder --chown=studio:studio /app/public ./public\n', ''), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'k8s-preview-web-dockerfile-missing-public-copy'):
                validate_k8s_preview_contracts(root)


class TestWave1XlsxNumberIntegrityP009(unittest.TestCase):
    def test_rejects_underscore_plus_nonfinite_and_preserves_64bit_int_and_leading_zero(self) -> None:
        raw = _make_minimal_xlsx('001234', '100')
        model = extract_office_edit_model(raw, 'xlsx')
        cells = {c['cell_ref']: c for c in model['sheets'][0]['cells']}

        for bad_num in ('1_000', '+100', 'NaN', 'Infinity', '-Infinity', '1e400', '2e308', '9.99e308', True, False, ''):
            with self.assertRaises(OfficePatchError):
                apply_office_patch(
                    raw,
                    'xlsx',
                    [{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B1', 'value_type': 'number', 'value': bad_num}],
                )

        # 64-bit integer via Python int AND decimal string must round-trip without float truncation
        big_int = 9007199254740993
        patched_int = apply_office_patch(
            raw,
            'xlsx',
            [
                {'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B1', 'value_type': 'number', 'value': big_int, 'expected_sha256': cells['B1']['expected_sha256']},
                {'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'A1', 'value_type': 'string', 'value': '001234', 'expected_sha256': cells['A1']['expected_sha256']},
                {'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'C1', 'value_type': 'string', 'value': '   '},
            ],
        )
        m2 = extract_office_edit_model(patched_int.raw_bytes, 'xlsx')
        c2 = {c['cell_ref']: c for c in m2['sheets'][0]['cells']}
        self.assertEqual(c2['B1']['display'], '9007199254740993')
        self.assertEqual(c2['B1']['value'], 9007199254740993)
        self.assertEqual(c2['A1']['raw_type'], 'string')
        self.assertEqual(c2['A1']['display'], '001234')
        self.assertEqual(c2['C1']['raw_type'], 'string')
        self.assertEqual(c2['C1']['display'], '   ')

        patched_str = apply_office_patch(
            raw,
            'xlsx',
            [{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'B1', 'value_type': 'number', 'value': '9007199254740995'}],
        )
        m3 = extract_office_edit_model(patched_str.raw_bytes, 'xlsx')
        c3 = {c['cell_ref']: c for c in m3['sheets'][0]['cells']}
        self.assertEqual(c3['B1']['display'], '9007199254740995')
        self.assertEqual(c3['B1']['value'], 9007199254740995)


class TestWave1SafeArchiveAndStreamingOfficeReAuth(unittest.TestCase):
    def test_safe_archive_blocks_zip_bomb_spoofed_size_overlap_and_utf16_xxe(self) -> None:
        # 1. ZIP bomb ratio / uncompressed cap
        bomb = _make_zip_bomb(2 * 1024 * 1024)
        with self.assertRaises(SafeArchiveError) as cm:
            with SafeZipArchive(bomb, limits=ArchiveLimits(max_compression_ratio=50.0)) as zf:
                zf.read_member('xl/worksheets/sheet1.xml')
        self.assertEqual(cm.exception.code, 'archive-compression-ratio-bomb')

        # artifact_scan_boundary rejects bomb
        obs = inspect_content(bomb, 'ooxml-xlsx', subject='test-bomb')
        self.assertNotEqual(obs.outcome, 'passed')

        # document_conversion_boundary rejects bomb
        status, _ = extract_doc_text(bomb, '.xlsx')
        self.assertEqual(status, 'failed')

        # 2. Spoofed file_size
        spoofed = _make_spoofed_file_size_zip()
        with self.assertRaises(SafeArchiveError) as cm2:
            with SafeZipArchive(spoofed) as zf:
                zf.read_member('doc.xml')
        self.assertIn(cm2.exception.code, ('archive-spoofed-file-size', 'archive-compression-ratio-bomb', 'archive-corrupt-member'))

        # 3. Overlapping / local-header-spoofed entries
        overlap = _make_overlapping_zip()
        with self.assertRaises(SafeArchiveError) as cm3:
            with SafeZipArchive(overlap):
                pass
        self.assertIn(cm3.exception.code, ('archive-overlapping-entries-forbidden', 'archive-local-header-name-mismatch'))

        # 4. UTF-16 LE BOM XXE and lowercase <!doctype
        utf16_xxe = '<?xml version="1.0" encoding="UTF-16"?><!doctype foo [<!entity xxe SYSTEM "file:///etc/passwd">]><root/>'.encode('utf-16')
        with self.assertRaises(SafeXmlError) as cm4:
            parse_xml_strict(utf16_xxe, 'evil.xml')
        self.assertEqual(cm4.exception.code, 'xml-doctype-or-entity-forbidden')

        # UTF-16 XXE inside OOXML rejected by office_ooxml_patch, inspect_content, and inspect_zip_office_file
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('[Content_Types].xml', '<Types/>')
            zf.writestr('_rels/.rels', '<Relationships/>')
            zf.writestr('xl/workbook.xml', utf16_xxe)
        evil_xlsx = buf.getvalue()

        with self.assertRaises(OfficePatchError) as cm5:
            extract_office_edit_model(evil_xlsx, 'xlsx')
        self.assertEqual(cm5.exception.code, 'office-patch-xxe-doctype-forbidden')

        obs_xxe = inspect_content(evil_xlsx, 'ooxml-xlsx', subject='test-utf16-xxe')
        self.assertEqual(obs_xxe.outcome, 'failed')
        self.assertEqual(obs_xxe.reason, 'unsafe-xml')

        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'evil.xlsx'
            p.write_bytes(evil_xlsx)
            _, _, zerr = inspect_zip_office_file(p)
            self.assertEqual(zerr, 'office-unsafe-xml-or-external-ref')

        # 5. UTF-32-LE without BOM valid XML parses cleanly, while UTF-32-LE XXE is blocked
        u32le_ok = '<?xml version="1.0"?><root><item>ok</item></root>'.encode('utf-32-le')
        self.assertEqual(parse_xml_strict(u32le_ok, 'u32le.xml').tag, 'root')
        u32le_xxe = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><root/>'.encode('utf-32-le')
        with self.assertRaises(SafeXmlError) as cm_u32:
            parse_xml_strict(u32le_xxe, 'u32le_xxe.xml')
        self.assertEqual(cm_u32.exception.code, 'xml-doctype-or-entity-forbidden')

        # 6. Small legitimate repetitive worksheet (< 256 KiB, high ratio) is NOT falsely flagged as a bomb
        small_rep_buf = io.BytesIO()
        with zipfile.ZipFile(small_rep_buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('[Content_Types].xml', '<Types><Override ContentType="spreadsheetml"/></Types>')
            zf.writestr('xl/workbook.xml', '<workbook/>')
            zf.writestr('xl/worksheets/sheet1.xml', '<sheet>' + ('<row/>' * 1500) + '</sheet>')
        small_rep_bytes = small_rep_buf.getvalue()
        fmt_small, _, err_small = inspect_zip_office(small_rep_bytes)
        self.assertIsNone(err_small)
        self.assertEqual(fmt_small, 'xlsx')
        with tempfile.TemporaryDirectory() as td:
            p_small = Path(td) / 'small.xlsx'
            p_small.write_bytes(small_rep_bytes)
            fmt_sf, _, err_sf = inspect_zip_office_file(p_small)
            self.assertIsNone(err_sf)
            self.assertEqual(fmt_sf, 'xlsx')

        # 7. Spoofed file_size + matching fake prefix CRC ZIP bomb inside a non-XML member (`word/media/bomb.bin`)
        # Even when BOTH file_size=10 AND CRC=crc32(first 10 bytes) are spoofed (fooling stdlib zipfile.ZipFile.open),
        # SafeZipArchive's direct raw DEFLATE stream decompressor catches it in BOTH inspect_zip_office & inspect_zip_office_file!
        media_bomb_buf = io.BytesIO()
        with zipfile.ZipFile(media_bomb_buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('[Content_Types].xml', '<Types><Override ContentType="wordprocessingml"/></Types>')
            zf.writestr('word/document.xml', '<doc/>')
            zf.writestr('word/media/bomb.bin', b'A' * (2 * 1024 * 1024))
        media_bomb_raw = bytearray(media_bomb_buf.getvalue())
        fake_crc = zlib.crc32(b'A' * 10) & 0xFFFFFFFF
        idx_lfh = media_bomb_raw.find(b'word/media/bomb.bin') - 30
        struct.pack_into('<I', media_bomb_raw, idx_lfh + 14, fake_crc)
        struct.pack_into('<I', media_bomb_raw, idx_lfh + 22, 10)
        idx_cd = media_bomb_raw.rfind(b'word/media/bomb.bin') - 46
        struct.pack_into('<I', media_bomb_raw, idx_cd + 16, fake_crc)
        struct.pack_into('<I', media_bomb_raw, idx_cd + 24, 10)
        _, _, err_mb_mem = inspect_zip_office(bytes(media_bomb_raw))
        self.assertIn(err_mb_mem, ('archive-compression-ratio-bomb', 'archive-spoofed-file-size'))
        with tempfile.TemporaryDirectory() as td:
            p_mb = Path(td) / 'media_bomb.docx'
            p_mb.write_bytes(bytes(media_bomb_raw))
            _, _, err_mb_file = inspect_zip_office_file(p_mb)
            self.assertIn(err_mb_file, ('archive-bomb-ratio-exceeded', 'archive-spoofed-file-size'))

        # 8. Bit-3 streaming ZIP succeeds, while LFH/CD encryption flag mismatch fails closed
        class _NonSeekable(io.RawIOBase):
            def __init__(self) -> None:
                self.buf = bytearray()
            def writable(self) -> bool:
                return True
            def seekable(self) -> bool:
                return False
            def write(self, b: bytes) -> int:
                self.buf.extend(b)
                return len(b)

        ns = _NonSeekable()
        with zipfile.ZipFile(ns, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('doc.xml', '<ok/>')
        with SafeZipArchive(bytes(ns.buf)) as zf:
            self.assertEqual(zf.read_member('doc.xml'), b'<ok/>')

        flag_buf = io.BytesIO()
        with zipfile.ZipFile(flag_buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('doc.xml', '<ok/>')
        flag_raw = bytearray(flag_buf.getvalue())
        lf_flags = struct.unpack_from('<H', flag_raw, 6)[0]
        struct.pack_into('<H', flag_raw, 6, lf_flags | 0x01)
        with self.assertRaises(SafeArchiveError) as cm_flag:
            with SafeZipArchive(bytes(flag_raw)):
                pass
        self.assertEqual(cm_flag.exception.code, 'archive-local-header-flag-mismatch')

    def test_streaming_disguised_xlsx_as_docx_reauthorizes_on_real_format_p008(self) -> None:
        xlsx_bytes = _make_minimal_xlsx('secret-sheet', '42')
        # Construct a StreamHandle pretending total_bytes > HARD_MAX_INLINE_BYTES? No, use a real
        # xlsx whose size exceeds HARD_MAX_INLINE_BYTES or force stream path by mocking total_bytes=None!
        # When `total_bytes=None`, PreviewService takes the streaming path directly without materializing!
        sha = hashlib.sha256(xlsx_bytes).hexdigest()

        def _stream_resolver(*, tenant_id, principal_id, session_id, path, max_bytes):
            sh = StreamedSourceHandle(
                header_bytes=xlsx_bytes[:64],
                total_bytes=None,
                stream_factory=lambda: iter([xlsx_bytes]),
                close_fn=lambda: None,
            )
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename='innocent.docx',
                byte_length=len(xlsx_bytes),
                version_token=f'sbx:{sha[:16]}:{len(xlsx_bytes)}',
                sha256=sha,
                raw_bytes=None,
                stream_handle=sh,
                declared_mime='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            )

        with tempfile.TemporaryDirectory() as td:
            svc = PreviewService(Path(td) / 'preview', sandbox_resolver=_stream_resolver)
            try:
                # Policy allows docx but DISABLES xlsx!
                pol = svc.get_preview_policy(tenant_id='acme', principal_id='admin')
                rules = dict(pol['effective']['formats'])
                rules['docx'] = {**rules['docx'], 'allow_preview': True, 'allow_download': True}
                rules['xlsx'] = {**rules['xlsx'], 'allow_preview': False, 'allow_download': False}
                svc.put_preview_policy(
                    tenant_id='acme',
                    principal_id='admin',
                    payload={'expected_version': pol['scope_version'], 'policy': {'formats': rules}, 'reason': 'disable-xlsx'},
                )
                src_payload = {'kind': 'sandbox_file', 'session_id': 's1', 'path': '/mnt/user-data/workspace/innocent.docx'}
                with self.assertRaisesRegex(PreviewForbiddenError, 'preview-and-download-forbidden'):
                    svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src_payload)

                # Now allow xlsx preview: must report authentic format='xlsx' and keep BP03R3 scan_outcome != 'passed'
                pol2 = svc.get_preview_policy(tenant_id='acme', principal_id='admin')
                rules2 = dict(pol2['effective']['formats'])
                rules2['xlsx'] = {**rules2['xlsx'], 'allow_preview': True, 'allow_download': True}
                svc.put_preview_policy(
                    tenant_id='acme',
                    principal_id='admin',
                    payload={'expected_version': pol2['scope_version'], 'policy': {'formats': rules2}, 'reason': 'enable-xlsx'},
                )
                desc = svc.resolve_preview(tenant_id='acme', principal_id='alice', source_payload=src_payload)
                self.assertEqual(desc['representation']['format'], 'xlsx')
                stored = svc._load_authorized_descriptor(
                    tenant_id='acme',
                    principal_id='alice',
                    descriptor_id=desc['descriptor_id'],
                )
                stored_doc = stored[1]
                self.assertEqual(stored_doc.get('_scan_outcome'), 'unresolved')
            finally:
                svc.close()

    def test_streaming_share_disguised_xlsx_as_docx_reauthorizes_on_real_format_p008(self) -> None:
        # Build a >16 MiB valid XLSX (padded with stored media entry) disguised as `.docx`
        # so PreviewShareService hits the `item_byte_len > full_inspect_cap` streaming branch!
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_STORED) as zf:
            zf.writestr(
                '[Content_Types].xml',
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Default Extension="bin" ContentType="application/octet-stream"/>'
                '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                '</Types>',
            )
            zf.writestr('_rels/.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>')
            zf.writestr('xl/workbook.xml', '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>')
            zf.writestr('xl/media/pad.bin', b'X' * (16 * 1024 * 1024 + 4096))
        big_xlsx = buf.getvalue()
        sha = hashlib.sha256(big_xlsx).hexdigest()

        def _stream_resolver(*, tenant_id, principal_id, session_id, path, max_bytes):
            def _chunks():
                mv = memoryview(big_xlsx)
                step = 1024 * 1024
                for off in range(0, len(big_xlsx), step):
                    yield bytes(mv[off : off + step])
            sh = StreamedSourceHandle(
                header_bytes=big_xlsx[:64],
                total_bytes=len(big_xlsx),
                stream_factory=_chunks,
                close_fn=lambda: None,
            )
            return SourceSnapshot(
                source=PreviewSource(kind='sandbox_file', session_id=session_id, path=path),
                filename='disguised.docx',
                byte_length=len(big_xlsx),
                version_token=f'sbx:{sha[:16]}:{len(big_xlsx)}',
                sha256=sha,
                raw_bytes=None,
                stream_handle=sh,
                declared_mime='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            )

        with tempfile.TemporaryDirectory() as td:
            svc = PreviewService(Path(td) / 'preview', sandbox_resolver=_stream_resolver)
            share_svc = PreviewShareService(svc)
            try:
                pol = svc.get_preview_policy(tenant_id='acme', principal_id='admin')
                rules = dict(pol['effective']['formats'])
                rules['docx'] = {**rules['docx'], 'allow_preview': True, 'allow_download': True}
                rules['xlsx'] = {**rules['xlsx'], 'allow_preview': False, 'allow_download': False}
                svc.put_preview_policy(
                    tenant_id='acme',
                    principal_id='admin',
                    payload={
                        'expected_version': pol['scope_version'],
                        'policy': {
                            'allow_external_share': True,
                            'allow_public_link_share': True,
                            'formats': rules,
                        },
                        'reason': 'disable-xlsx-share',
                    },
                )
                share_payload = {
                    'session_id': 's-share',
                    'visibility': 'tenant_internal',
                    'title': 'Disguised Office Share',
                    'items': [
                        {'kind': 'sandbox_file', 'session_id': 's-share', 'path': '/mnt/user-data/workspace/disguised.docx'}
                    ],
                }
                with self.assertRaisesRegex(PreviewForbiddenError, 'share-format-preview-disabled:xlsx'):
                    share_svc.create_share(tenant_id='acme', principal_id='alice', payload=share_payload)

                # Enable xlsx: tenant_authenticated share succeeds with authentic format='xlsx',
                # while public_link STILL fails closed on BP03R3 `unresolved`!
                pol2 = svc.get_preview_policy(tenant_id='acme', principal_id='admin')
                rules2 = dict(pol2['effective']['formats'])
                rules2['xlsx'] = {**rules2['xlsx'], 'allow_preview': True, 'allow_download': True}
                svc.put_preview_policy(
                    tenant_id='acme',
                    principal_id='admin',
                    payload={
                        'expected_version': pol2['scope_version'],
                        'policy': {
                            'allow_external_share': True,
                            'allow_public_link_share': True,
                            'formats': rules2,
                        },
                        'reason': 'enable-xlsx-share',
                    },
                )
                created = share_svc.create_share(tenant_id='acme', principal_id='alice', payload=share_payload)
                view = share_svc.get_public_share_view(
                    token=created['share_token'],
                    visitor_tenant_id='acme',
                    visitor_principal_id='alice',
                )
                self.assertEqual(view['items'][0]['format'], 'xlsx')

                pub_payload = {**share_payload, 'visibility': 'public_link'}
                with self.assertRaisesRegex(PreviewForbiddenError, 'share-item-bp03r3-blocked'):
                    share_svc.create_share(tenant_id='acme', principal_id='alice', payload=pub_payload)
            finally:
                svc.close()


class TestWave1AuthzRbacAdmissionAndOssP004P005P106P121(unittest.TestCase):
    def test_oss_fail_closed_contract_and_adapter_p121(self) -> None:
        spec = StorageConnectionSpec.from_payload(
            'acme',
            {
                'schema_version': 1,
                'connection_id': 'oss-main',
                'backend_kind': 'object_storage',
                'provider': 'oss',
                'endpoint_url': 'https://oss-cn-hangzhou.aliyuncs.com',
                'allowed_buckets': ['my-bucket'],
                'allowed_operations': ['read', 'overwrite', 'create_copy'],
                'supports_conditional_write': True,
            },
            state='active',
        )
        self.assertFalse(spec.supports_conditional_write)
        self.assertFalse(spec.can_overwrite())
        self.assertFalse(spec.can_create_copy())

        # Direct adapter call with manually forced supports_conditional_write=True must STILL fail closed!
        forced_spec = StorageConnectionSpec(
            connection_id='oss-legacy',
            tenant_id='acme',
            display_name='OSS Legacy',
            backend_kind='object_storage',
            provider='oss',
            state='active',
            allowed_operations=('read', 'overwrite', 'create_copy'),
            endpoint_url='https://oss-cn-hangzhou.aliyuncs.com',
            allowed_buckets=('my-bucket',),
            supports_conditional_write=True,
        )
        adapter = ObjectStorageAdapter()
        src = PreviewSource(kind='object_storage', connection_id='oss-legacy', bucket='my-bucket', object_key='a.txt')
        with self.assertRaisesRegex(PermissionError, 'storage-oss-conditional-write-unsupported'):
            adapter.write_conditional(forced_spec, src, b'data', expected_version_token='etag:abc', create_only=False)
        with self.assertRaisesRegex(PermissionError, 'storage-oss-conditional-write-unsupported'):
            adapter.write_conditional(forced_spec, src, b'data', expected_version_token=None, create_only=True)

    def test_p005_in_tx_platform_admin_recheck_and_suspended_to_active_anti_lockout(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            plat_policy = StaticPlatformAdminPolicy({'padmin1': ['platform_admin'], 'padmin2': ['platform_admin']})
            rt = MultiTenantPlatformRuntime(
                Path(td),
                platform_admin_policy=plat_policy,
            )
            try:
                t1 = rt.platform_create_tenant('padmin1', {'tenant_id': 'acme', 'display_name': 'Acme'})['tenant']
                # Set dynamic tenant RBAC with one tenant_admin
                r1 = rt.platform_put_tenant_rbac_policy(
                    'padmin1', 'acme', {'expected_version': 0, 'bindings': {'tadmin': ['tenant_admin']}, 'reason': 'init'}
                )
                # Suspend tenant
                t2 = rt.platform_transition_tenant(
                    'padmin1', 'acme', 'suspended', {'expected_version': t1['version'], 'reason': 'maint'}
                )['tenant']
                # While suspended, removing last tenant_admin is permitted
                rt.platform_put_tenant_rbac_policy(
                    'padmin1', 'acme', {'expected_version': r1['version'], 'bindings': {'viewer': ['auditor']}, 'reason': 'strip'}
                )
                # Attempting suspended -> active MUST fail atomically inside transition_tenant with anti-lockout
                cp = rt._get_control_plane_store(create=False)
                assert cp is not None
                with self.assertRaisesRegex(ControlPlaneConflictError, 'rbac-anti-lockout-last-tenant-admin:acme'):
                    cp.transition_tenant(
                        tenant_id='acme',
                        expected_version=t2['version'],
                        target_state='active',
                        actor='padmin1',
                        reason='reactivate',
                        request_digest='sha256:test',
                    )

                # In-tx platform admin revocation blocks platform writes even if pre-tx check passed
                rt.platform_put_platform_rbac_policy(
                    'padmin1',
                    {'expected_version': 0, 'bindings': {'padmin2': ['platform_admin']}, 'reason': 'handoff'},
                )
                # padmin1 is now revoked in dynamic platform RBAC -> passing padmin1's tx authorizer into cp.put_rbac_policy fails closed!
                stale_authz = rt._make_platform_tx_authorizer('padmin1', 'platform:rbac:write')
                with self.assertRaisesRegex(PermissionError, 'platform-rbac-permission-denied:platform:rbac:write'):
                    cp.put_rbac_policy(
                        scope='tenant',
                        tenant_id='acme',
                        expected_version=2,
                        bindings={'tadmin': ['tenant_admin']},
                        actor='padmin1',
                        reason='stale-actor',
                        request_digest='sha256:stale',
                        actor_authorizer=stale_authz,
                    )
                # Direct platform-scope put_rbac_policy also enforces actor_authorizer in-tx
                with self.assertRaisesRegex(PermissionError, 'platform-rbac-permission-denied:platform:rbac:write'):
                    cp.put_rbac_policy(
                        scope='platform',
                        tenant_id=None,
                        expected_version=1,
                        bindings={'padmin1': ['platform_admin']},
                        actor='padmin1',
                        reason='stale-platform-actor',
                        request_digest='sha256:stale-plat',
                        actor_authorizer=stale_authz,
                    )
            finally:
                rt.close()

    def test_p106_strict_bool_config_revision_and_persisted_admission(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            store = SqliteSandboxStateStore(Path(td) / 'sbx.db')
            try:
                c1 = store.upsert_connection(
                    tenant_id='acme',
                    connection_id='default',
                    adapter_kind='neutral_http',
                    endpoint_url='https://sbx.example.com',
                    service_identity='https://sbx.example.com',
                    logical_secret_id=None,
                    egress_scope='default',
                    guarantee_tier='reconcilable_exec',
                    endpoint_fencing_proven=True,
                    approved_profiles=['workspace', 'exec'],
                )
                self.assertEqual(c1['config_revision'], 1)
                self.assertFalse(c1['formal_admitted'])
                self.assertFalse(c1['tenant_explicit_grant'])

                # String "false" MUST be rejected instead of coerced to True
                with self.assertRaisesRegex(ValueError, 'sandbox-connection-invalid-tenant-explicit-grant'):
                    store.transition_connection_state(
                        tenant_id='acme',
                        connection_id='default',
                        new_state='active',
                        expected_version=c1['version'],
                        formal_admitted=True,
                        tenant_explicit_grant='false',  # type: ignore[arg-type]
                    )

                # Restricted tier requires tenant_explicit_grant=True
                with self.assertRaisesRegex(PermissionError, 'tenant-explicit-grant-required'):
                    store.transition_connection_state(
                        tenant_id='acme',
                        connection_id='default',
                        new_state='active',
                        expected_version=c1['version'],
                        formal_admitted=True,
                        tenant_explicit_grant=False,
                    )

                # Activating increments state version but keeps config_revision=1 and persists admission flags
                c_act = store.transition_connection_state(
                    tenant_id='acme',
                    connection_id='default',
                    new_state='active',
                    expected_version=c1['version'],
                    formal_admitted=True,
                    tenant_explicit_grant=True,
                )
                self.assertEqual(c_act['version'], 2)
                self.assertEqual(c_act['config_revision'], 1)
                self.assertTrue(c_act['formal_admitted'])
                self.assertTrue(c_act['tenant_explicit_grant'])

                # Disabling keeps config_revision=1
                c_dis = store.transition_connection_state(
                    tenant_id='acme',
                    connection_id='default',
                    new_state='disabled',
                    expected_version=c_act['version'],
                )
                self.assertEqual(c_dis['version'], 3)
                self.assertEqual(c_dis['config_revision'], 1)

                # Reconfiguring via upsert increments config_revision and resets admission flags
                c_upd = store.upsert_connection(
                    tenant_id='acme',
                    connection_id='default',
                    adapter_kind='neutral_http',
                    endpoint_url='https://sbx2.example.com',
                    service_identity='https://sbx2.example.com',
                    logical_secret_id=None,
                    egress_scope='default',
                    guarantee_tier='durable_dedup_exec',
                    endpoint_fencing_proven=True,
                    approved_profiles=['workspace', 'exec'],
                    expected_version=c_dis['version'],
                )
                self.assertEqual(c_upd['config_revision'], 2)
                self.assertFalse(c_upd['formal_admitted'])
                self.assertFalse(c_upd['tenant_explicit_grant'])
            finally:
                store.close()

        # Invalid apply_ctk_evidence='false' must raise ValueError BEFORE probing and without corrupting health!
        with tempfile.TemporaryDirectory() as td2:
            rt = MultiTenantPlatformRuntime(
                Path(td2),
                rbac_policy=StaticTenantRbacPolicy({'acme': {'admin': ['tenant_admin']}}),
            )
            try:
                rt.upsert_tenant_sandbox_connection('acme', 'admin', 'acme', {
                    'connection_id': 'c-ctk',
                    'adapter_kind': 'neutral_http',
                    'endpoint_url': 'https://sbx.example.com',
                    'service_identity': 'https://sbx.example.com',
                    'egress_scope': 'default',
                    'guarantee_tier': 'durable_dedup_exec',
                    'approved_profiles': ['workspace'],
                })
                with self.assertRaisesRegex(ValueError, 'sandbox-connection-invalid-apply-ctk-evidence'):
                    rt.probe_tenant_sandbox_connection('acme', 'admin', 'acme', 'c-ctk', {'apply_ctk_evidence': 'false'})
                conns = rt.list_tenant_sandbox_connections('acme', 'admin', 'acme')['connections']
                self.assertEqual(conns[0]['health_status'], 'unknown')
            finally:
                rt.close()

    def test_p004_renew_requires_active_grant_and_view_takeover_rejected(self) -> None:
        class _FakeObsProvider:
            def is_configured(self) -> bool:
                return True

            def provider_name(self) -> str:
                return 'fake-obs'

            def health(self):
                return {'ok': True}

            def list_capabilities(self):
                return [{'id': 'coding'}]

            def create_workspace(self, workspace_id, capabilities, **kw):
                return {'workspace_id': workspace_id}

            def inspect_workspace(self, workspace_id):
                return {'workspace_id': workspace_id, 'slots': []}

            def ensure_capability(self, workspace_id, capability, **kw):
                return {'workspace_id': workspace_id, 'capability': capability}

            def detach_capability(self, workspace_id, capability, **kw):
                return {'detached': True}

            def exec_in_workspace(self, workspace_id, **kw):
                return {'exit_code': 0, 'stdout': '', 'stderr': ''}

            def issue_slot_grant(self, workspace_id, capability, **kw):
                return {'grant_id': 'sg-1', 'access_mode': kw.get('access_mode', 'view')}

            def revoke_grant(self, grant_id):
                return {'revoked': True}

            def destroy_workspace(self, workspace_id, **kw):
                return {'destroyed': True}

            def execute_workspace_python(self, workspace_id, code, **kw):
                return {'exit_code': 0, 'stdout': '', 'stderr': ''}

            def list_workspace_files(self, workspace_id, **kw):
                return {'entries': []}

            def read_workspace_file(self, workspace_id, path, **kw):
                return {'content_bytes': b''}

            def write_workspace_file(self, workspace_id, path, content_bytes, **kw):
                return {'written': True}

            def acquire_control_lease(self, workspace_id, slot, **kw):
                return {'control_lease_id': 'cl-1', 'control_fence': 1, 'expires_at': 9999999999.0}

            def renew_control_lease(self, lease_id, **kw):
                return {'control_lease_id': lease_id, 'control_fence': 1, 'expires_at': 9999999999.0}

            def release_control_lease(self, lease_id):
                return {'released': True}

            def get_workspace_observation(self, workspace_id):
                return {'slots': []}

            def capture_slot_frame(self, workspace_id, slot, **kw):
                return b''

            def issue_live_connection(self, workspace_id, slot, **kw):
                return {'connection_id': 'conn-1', 'access_mode': kw.get('access_mode', 'view')}

            def list_network_policies(self):
                return []

            def revoke_live_connection(self, connection_id):
                return {'revoked': True}

            def get_workspace_observation_snapshot(self, workspace_id):
                return {'slots': []}

            def list_slot_observations(self, workspace_id):
                return []

            def start_slot_recording(self, workspace_id, slot, **kw):
                return {'recording_id': 'rec-1'}

            def stop_slot_recording(self, workspace_id, recording_id, **kw):
                return {'stopped': True}

            def get_recording(self, recording_id):
                return {'recording_id': recording_id, 'status': 'stopped'}

            def download_recording_media(self, recording_id, **kw):
                return b''

            def delete_recording(self, recording_id):
                return {'deleted': True}

        with tempfile.TemporaryDirectory() as td:
            rbac = StaticTenantRbacPolicy({
                'acme': {
                    'admin': ['tenant_admin'],
                    'op': ['agent_operator'],
                }
            })
            rt = MultiTenantPlatformRuntime(
                Path(td),
                rbac_policy=rbac,
                sandbox_provider=_FakeObsProvider(),
            )
            try:
                rt.issue_agent_grant('acme', 'admin', 'acme', {
                    'grant_id': 'g1', 'principal_id': 'admin', 'allowed_models': ['m'], 'budget_token_limit': 10000,
                })
                rt.create_agent_session('acme', 'admin', 'acme', {'session_id': 's1', 'grant_id': 'g1'})
                # Acquire control lease while grant is active
                acq = rt.acquire_session_computer_control('acme', 'admin', 'acme', 's1', {'slot': 'coding'})
                lid = acq['control_lease']['control_lease_id']
                self.assertEqual(lid, 'cl-1')

                # Reject view + takeover=True
                with self.assertRaisesRegex(ValueError, 'computer-connection-takeover-requires-control-mode'):
                    rt.update_session_computer_connection_mode(
                        'acme', 'admin', 'acme', 's1', 'conn-1', {'access_mode': 'view', 'takeover': True}
                    )

                # Revoke agent grant -> renewing existing control lease MUST fail closed!
                rt.revoke_agent_grant('acme', 'admin', 'acme', 'g1')
                with self.assertRaisesRegex(PermissionError, 'sandbox-grant-revoked'):
                    rt.renew_session_computer_control('acme', 'admin', 'acme', 's1', lid, {'ttl_seconds': 30})
            finally:
                rt.close()


if __name__ == '__main__':
    unittest.main()
