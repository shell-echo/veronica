"""Pure-stdlib, bounded, structural OOXML edit-model extractor and lossless patcher.

Zero external dependencies (Python 3.14+ stdlib only).

Design invariants:
  - Functional & storage-blind: operates strictly on raw bytes with no filesystem,
    network, or credential access.
  - Never reverse-engineers Office files from lossy preview output; always reads
    the authoritative source package and binds every editable target to stable
    OOXML identifiers plus a content SHA-256 precondition (`expected_sha256`).
  - Preserves untouched ZIP members byte-for-byte verbatim (original bytes &
    compression method) and preserves XML namespace declarations (`mc:Ignorable`
    prefixes included) on modified parts.
  - Atomic batch execution: any missing target, hash mismatch, unsupported node
    (formula, merged slave cell, multi-style/field/tracked-change paragraph,
    section-bound slide deck), or safety-budget violation rejects the entire
    patch cleanly without partial output.
  - Fail-closed against encrypted packages, digital signatures, VBA/ActiveX
    macros, XXE/DOCTYPE declarations, path traversal, and ZIP decompression bombs.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import hashlib
import io
import math
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple
import xml.etree.ElementTree as ET
import zipfile

from veronica.safe_archive import (
    ArchiveLimits,
    SafeArchiveError,
    SafeXmlError,
    SafeZipArchive,
    decode_xml_bytes_strict,
    parse_xml_strict,
)


# ── Namespaces & Constants ───────────────────────────────────────────────────

NS_SPREADSHEET = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
NS_WORD = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS_PRES = 'http://schemas.openxmlformats.org/presentationml/2006/main'
NS_DRAWING = 'http://schemas.openxmlformats.org/drawingml/2006/main'
NS_REL_DOC = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
NS_REL_PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'
NS_CONTENT_TYPES = 'http://schemas.openxmlformats.org/package/2006/content-types'
NS_XML = 'http://www.w3.org/XML/1998/namespace'

_CELL_REF_RE = re.compile(r'^([A-Z]{1,3})([1-9][0-9]{0,6})$')
_OOXML_INT_LITERAL_RE = re.compile(r'^-?(?:0|[1-9][0-9]*)$')
_OOXML_NUMBER_LITERAL_RE = re.compile(r'^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?$')
_OOXML_NUMBER_MAX_LEN = 64
_OOXML_NUMBER_MAX_ABS_EXP = 308
_OOXML_NON_FINITE_TOKENS = frozenset({'nan', '+nan', '-nan', 'inf', '+inf', '-inf', 'infinity', '+infinity', '-infinity'})
_XML_DANGEROUS_RE = re.compile(rb'<!(?:DOCTYPE|ENTITY)\b', re.IGNORECASE)
_XMLNS_DECL_RE = re.compile(rb'\bxmlns(?::([A-Za-z_][\w.\-]*))?\s*=\s*(["\'])([^"\']+)\2')

SUPPORTED_PATCH_OPERATIONS: Dict[str, Tuple[str, ...]] = {
    'xlsx': ('xlsx_set_cell',),
    'docx': ('docx_set_paragraph',),
    'pptx': ('pptx_set_text', 'pptx_set_notes', 'pptx_reorder_slides'),
}


class OfficePatchError(ValueError):
    """Structured error raised on invalid, conflicted, or unsupported OOXML patches."""

    def __init__(self, code: str, detail: str = '', *, status_code: int = 400) -> None:
        self.code = code
        self.detail = detail
        self.status_code = int(status_code)
        super().__init__(f'{code}: {detail}' if detail else code)


@dataclass(frozen=True)
class OfficePatchLimits:
    max_source_bytes: int = 25 * 1024 * 1024
    max_output_bytes: int = 25 * 1024 * 1024
    max_patch_bytes: int = 256 * 1024
    max_operations: int = 100
    max_text_chars: int = 16384
    max_zip_entries: int = 4096
    max_total_uncompressed: int = 64 * 1024 * 1024
    max_compression_ratio: float = 100.0
    max_cells_in_model: int = 12000


@dataclass(frozen=True)
class OfficePatchResult:
    raw_bytes: bytes
    sha256: str
    applied_count: int
    modified_parts: Tuple[str, ...]
    summary: Dict[str, Any]


# ── Helpers ──────────────────────────────────────────────────────────────────

def _text_sha256(value: str) -> str:
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _col_letters_to_index(letters: str) -> int:
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - 64)
    return idx


def _index_to_col_letters(idx: int) -> str:
    n = idx
    out = ''
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def _parse_cell_ref(ref: str) -> Tuple[int, int]:
    m = _CELL_REF_RE.match(ref.strip().upper())
    if not m:
        raise OfficePatchError('office-patch-invalid-cell-ref', ref)
    return int(m.group(2)), _col_letters_to_index(m.group(1))


def _local_tag(tag: str) -> str:
    if '}' in tag:
        return tag.rsplit('}', 1)[1]
    return tag


def _norm_zip_target(base_part: str, rel_target: str) -> str:
    t = rel_target.replace('\\', '/').strip()
    if t.startswith('/'):
        parts = [p for p in t.lstrip('/').split('/') if p and p != '.']
    else:
        base_dir = base_part.rsplit('/', 1)[0] if '/' in base_part else ''
        raw_parts = ([p for p in base_dir.split('/') if p] if base_dir else []) + t.split('/')
        parts = []
        for seg in raw_parts:
            if not seg or seg == '.':
                continue
            if seg == '..':
                if not parts:
                    raise OfficePatchError('office-patch-unsafe-rel-target', rel_target)
                parts.pop()
            else:
                parts.append(seg)
    return '/'.join(parts)


def _rels_path_for_part(part_uri: str) -> str:
    if '/' in part_uri:
        folder, fname = part_uri.rsplit('/', 1)
        return f'{folder}/_rels/{fname}.rels'
    return f'_rels/{part_uri}.rels'


def _read_and_validate_zip(
    source_bytes: bytes,
    limits: OfficePatchLimits,
) -> Tuple[List[Tuple[zipfile.ZipInfo, bytes]], Dict[str, bytes]]:
    if not source_bytes or len(source_bytes) > limits.max_source_bytes:
        raise OfficePatchError('office-patch-source-size-invalid')
    if not source_bytes.startswith(b'PK\x03\x04'):
        raise OfficePatchError('office-patch-not-ooxml-zip')

    arch_limits = ArchiveLimits(
        max_archive_bytes=limits.max_source_bytes,
        max_members=limits.max_zip_entries,
        max_total_uncompressed_bytes=limits.max_total_uncompressed,
        max_member_uncompressed_bytes=limits.max_total_uncompressed,
        max_compression_ratio=limits.max_compression_ratio,
    )
    entries: List[Tuple[zipfile.ZipInfo, bytes]] = []
    by_name: Dict[str, bytes] = {}
    try:
        with SafeZipArchive(source_bytes, limits=arch_limits) as zf:
            for info in zf.infolist():
                name = info.filename
                low = name.lower()
                if low.startswith('_xmlsignatures/') or '/_xmlsignatures/' in low:
                    raise OfficePatchError('office-patch-signed-package-readonly', status_code=403)
                if 'vbaproject' in low or '/activex/' in low or low.endswith('.vba'):
                    raise OfficePatchError('office-patch-macro-package-forbidden', status_code=403)
                data = zf.read_member(info)
                if low.endswith(('.xml', '.rels')):
                    try:
                        decode_xml_bytes_strict(data, name)
                    except SafeXmlError as xexc:
                        if xexc.code == 'xml-doctype-or-entity-forbidden':
                            raise OfficePatchError('office-patch-xxe-doctype-forbidden', name, status_code=403) from xexc
                        raise OfficePatchError('office-patch-invalid-xml', f'{name}: {xexc.code}') from xexc
                entries.append((info, data))
                by_name[name] = data
    except OfficePatchError:
        raise
    except SafeArchiveError as exc:
        code_map = {
            'archive-member-limit-exceeded': ('office-patch-too-many-zip-entries', 400),
            'archive-unsafe-path': ('office-patch-unsafe-zip-path', 400),
            'archive-duplicate-member': ('office-patch-duplicate-zip-entry', 400),
            'archive-encrypted-rejected': ('office-patch-encrypted-package-forbidden', 403),
            'archive-uncompressed-limit-exceeded': ('office-patch-zip-bomb-uncompressed-limit', 400),
            'archive-member-uncompressed-limit-exceeded': ('office-patch-zip-entry-too-large', 400),
            'archive-compression-ratio-bomb': ('office-patch-zip-bomb-ratio-limit', 400),
            'archive-overlapping-entries-forbidden': ('office-patch-zip-bomb-uncompressed-limit', 400),
        }
        mapped, st = code_map.get(exc.code, ('office-patch-corrupt-zip', 400))
        raise OfficePatchError(mapped, exc.detail or exc.code, status_code=st) from exc

    if '[Content_Types].xml' not in by_name or '_rels/.rels' not in by_name:
        raise OfficePatchError('office-patch-invalid-opc-package')
    return entries, by_name


def _parse_xml_strict(raw: bytes, part_name: str) -> ET.Element:
    try:
        return parse_xml_strict(raw, part_name)
    except SafeXmlError as exc:
        if exc.code == 'xml-doctype-or-entity-forbidden':
            raise OfficePatchError('office-patch-xxe-doctype-forbidden', part_name, status_code=403) from exc
        raise OfficePatchError('office-patch-invalid-xml', f'{part_name}: {exc}') from exc


def _extract_xmlns_decls(raw: bytes) -> List[Tuple[str, str]]:
    """Extract all xmlns declarations from the full root start tag (not bounded to 4 KiB)."""
    xml_decl_end = raw.find(b'?>')
    pos = xml_decl_end + 2 if xml_decl_end != -1 else 0
    # Skip comments / whitespace until the root opening tag
    while pos < len(raw):
        lt = raw.find(b'<', pos)
        if lt == -1:
            return []
        if raw[lt:lt + 4] == b'<!--':
            end_c = raw.find(b'-->', lt + 4)
            if end_c == -1:
                return []
            pos = end_c + 3
            continue
        if raw[lt:lt + 2] == b'<?':
            end_pi = raw.find(b'?>', lt + 2)
            if end_pi == -1:
                return []
            pos = end_pi + 2
            continue
        gt = raw.find(b'>', lt)
        if gt == -1:
            return []
        root_start_tag = raw[lt:gt + 1]
        decls: List[Tuple[str, str]] = []
        seen: Set[Tuple[str, str]] = set()
        for m in _XMLNS_DECL_RE.finditer(root_start_tag):
            prefix = m.group(1).decode('ascii', errors='ignore') if m.group(1) else ''
            uri = m.group(3).decode('utf-8', errors='ignore')
            key = (prefix, uri)
            if key not in seen:
                seen.add(key)
                decls.append(key)
        return decls
    return []


def _serialize_xml_preserving_namespaces(root: ET.Element, original_raw: bytes) -> bytes:
    """Serialize XML while preserving every original root xmlns binding & verifying mc:Ignorable."""
    decls = _extract_xmlns_decls(original_raw)
    # Build prefix->uri map and ensure default + prefixed namespaces are registered cleanly
    for prefix, uri in decls:
        try:
            ET.register_namespace(prefix, uri)
        except ValueError:
            pass
    body = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    # Re-inject any original root xmlns:prefix="..." bindings omitted by ElementTree (e.g. mc:Ignorable targets)
    existing_decls = set(_extract_xmlns_decls(body))
    existing_prefixes = {p for p, _ in existing_decls}
    missing_attrs: List[bytes] = []
    for prefix, uri in decls:
        if prefix and prefix not in existing_prefixes:
            safe_uri = uri.replace('"', '&quot;')
            missing_attrs.append(f' xmlns:{prefix}="{safe_uri}"'.encode('utf-8'))
            existing_prefixes.add(prefix)
    if missing_attrs:
        xml_decl_end = body.find(b'?>')
        start_search = xml_decl_end + 2 if xml_decl_end != -1 else 0
        root_open = body.find(b'<', start_search)
        root_close = body.find(b'>', root_open) if root_open != -1 else -1
        if root_close != -1:
            insert_pos = root_close - 1 if body[root_close - 1:root_close] == b'/' else root_close
            body = body[:insert_pos] + b''.join(missing_attrs) + body[insert_pos:]
    # Verify serialized XML parses cleanly and every mc:Ignorable prefix is bound
    final_decls = {p for p, _ in _extract_xmlns_decls(body) if p}
    final_root = _parse_xml_strict(body, 'serialized-part')
    for k, v in final_root.attrib.items():
        if _local_tag(k) == 'Ignorable':
            for pfx in str(v).split():
                if pfx and pfx not in final_decls:
                    raise OfficePatchError('office-patch-unbound-ignorable-prefix', pfx)
    return body


def _parse_relationships(raw: bytes, part_name: str) -> Dict[str, Tuple[str, str]]:
    """Return `{rId: (type_uri, target)}` from an OPC `.rels` XML part."""
    root = _parse_xml_strict(raw, part_name)
    out: Dict[str, Tuple[str, str]] = {}
    for rel in root:
        if _local_tag(rel.tag) != 'Relationship':
            continue
        rid = (rel.get('Id') or '').strip()
        rtype = (rel.get('Type') or '').strip()
        target = (rel.get('Target') or '').strip()
        mode = (rel.get('TargetMode') or '').strip().lower()
        if rid and target and mode != 'external':
            out[rid] = (rtype, target)
    return out


def _rebuild_zip(
    original_entries: Sequence[Tuple[zipfile.ZipInfo, bytes]],
    modified_parts: Mapping[str, bytes],
    removed_parts: Set[str],
    limits: OfficePatchLimits,
) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as zout:
        for info, orig_data in original_entries:
            if info.filename in removed_parts:
                continue
            payload = modified_parts.get(info.filename, orig_data)
            new_info = zipfile.ZipInfo(filename=info.filename, date_time=info.date_time)
            new_info.compress_type = info.compress_type
            new_info.external_attr = info.external_attr
            new_info.create_system = info.create_system
            zout.writestr(new_info, payload)
    out_bytes = buf.getvalue()
    if len(out_bytes) > limits.max_output_bytes:
        raise OfficePatchError('office-patch-output-size-exceeded')
    return out_bytes


# ── XLSX Edit Model & Patch ──────────────────────────────────────────────────

def _load_xlsx_shared_strings(by_name: Mapping[str, bytes]) -> List[str]:
    raw = by_name.get('xl/sharedStrings.xml')
    if not raw:
        return []
    root = _parse_xml_strict(raw, 'xl/sharedStrings.xml')
    out: List[str] = []
    for si in root:
        if _local_tag(si.tag) != 'si':
            continue
        texts: List[str] = []
        for elem in si.iter():
            if _local_tag(elem.tag) == 't' and elem.text:
                texts.append(elem.text)
        out.append(''.join(texts))
    return out


def _xlsx_workbook_sheets(by_name: Mapping[str, bytes]) -> List[Dict[str, Any]]:
    wb_raw = by_name.get('xl/workbook.xml')
    rels_raw = by_name.get('xl/_rels/workbook.xml.rels')
    if not wb_raw or not rels_raw:
        raise OfficePatchError('office-patch-xlsx-missing-workbook')
    wb_root = _parse_xml_strict(wb_raw, 'xl/workbook.xml')
    rels = _parse_relationships(rels_raw, 'xl/_rels/workbook.xml.rels')
    sheets: List[Dict[str, Any]] = []
    for elem in wb_root.iter():
        if _local_tag(elem.tag) != 'sheet':
            continue
        name = elem.get('name') or f'Sheet{len(sheets) + 1}'
        rid = elem.get(f'{{{NS_REL_DOC}}}id') or elem.get('r:id') or ''
        if not rid or rid not in rels:
            continue
        _, target = rels[rid]
        part_uri = _norm_zip_target('xl/workbook.xml', target)
        # Align strictly with preview_formats.py worksheet path rules so preview & edit sheets never diverge
        if not part_uri.startswith('xl/worksheets/') or not part_uri.endswith('.xml'):
            continue
        if part_uri not in by_name:
            continue
        sheets.append({
            'sheet_index': len(sheets),
            'sheet_r_id': rid,
            'sheet_name': name,
            'part_uri': part_uri,
        })
    return sheets


def _xlsx_merged_ranges(sheet_root: ET.Element) -> List[Tuple[int, int, int, int]]:
    """Return normalized `(min_r, max_r, min_c, max_c)` intervals for all `<mergeCell>` regions (O(1) per region)."""
    ranges: List[Tuple[int, int, int, int]] = []
    for elem in sheet_root.iter():
        if _local_tag(elem.tag) != 'mergeCell':
            continue
        ref = (elem.get('ref') or '').strip()
        if ':' not in ref:
            continue
        a, b = ref.split(':', 1)
        try:
            r1, c1 = _parse_cell_ref(a)
            r2, c2 = _parse_cell_ref(b)
        except OfficePatchError:
            continue
        ranges.append((min(r1, r2), max(r1, r2), min(c1, c2), max(c1, c2)))
    return ranges


def _is_merged_non_master(row_n: int, col_n: int, merged_ranges: Sequence[Tuple[int, int, int, int]]) -> bool:
    for min_r, max_r, min_c, max_c in merged_ranges:
        if min_r <= row_n <= max_r and min_c <= col_n <= max_c:
            if not (row_n == min_r and col_n == min_c):
                return True
    return False


def _inspect_xlsx_cell(
    c_elem: ET.Element,
    shared_strings: Sequence[str],
    merged_ranges: Sequence[Tuple[int, int, int, int]],
) -> Dict[str, Any]:
    ref = (c_elem.get('r') or '').strip().upper()
    row_n, col_n = _parse_cell_ref(ref)
    t_attr = (c_elem.get('t') or '').strip()
    f_elem = None
    v_elem = None
    is_elem = None
    for child in c_elem:
        lt = _local_tag(child.tag)
        if lt == 'f':
            f_elem = child
        elif lt == 'v':
            v_elem = child
        elif lt == 'is':
            is_elem = child

    if _is_merged_non_master(row_n, col_n, merged_ranges):
        return {
            'cell_ref': ref,
            'row': row_n,
            'col': col_n,
            'raw_type': 'merged',
            'value': None,
            'display': '',
            'formula': None,
            'editable': False,
            'readonly_reason': 'merged-cell-non-master',
            'expected_sha256': _text_sha256('merged|'),
        }

    if f_elem is not None:
        formula_txt = (f_elem.text or '').strip()
        cached_val = (v_elem.text or '') if v_elem is not None else ''
        return {
            'cell_ref': ref,
            'row': row_n,
            'col': col_n,
            'raw_type': 'formula',
            'value': cached_val,
            'display': cached_val,
            'formula': f'={formula_txt}' if formula_txt and not formula_txt.startswith('=') else (formula_txt or '='),
            'editable': False,
            'readonly_reason': 'formula-cell-use-pro-engine',
            'expected_sha256': _text_sha256(f'formula|{cached_val}'),
        }

    if t_attr == 'e':
        err_txt = (v_elem.text or '#ERR') if v_elem is not None else '#ERR'
        return {
            'cell_ref': ref,
            'row': row_n,
            'col': col_n,
            'raw_type': 'error',
            'value': err_txt,
            'display': err_txt,
            'formula': None,
            'editable': False,
            'readonly_reason': 'error-cell-readonly',
            'expected_sha256': _text_sha256(f'error|{err_txt}'),
        }

    if t_attr == 's':
        idx_str = (v_elem.text or '').strip() if v_elem is not None else ''
        val_str = shared_strings[int(idx_str)] if idx_str.isdigit() and int(idx_str) < len(shared_strings) else ''
        return {
            'cell_ref': ref,
            'row': row_n,
            'col': col_n,
            'raw_type': 'string',
            'value': val_str,
            'display': val_str,
            'formula': None,
            'editable': True,
            'readonly_reason': None,
            'expected_sha256': _text_sha256(f'string|{val_str}'),
        }

    if t_attr == 'inlineStr':
        parts = [el.text for el in is_elem.iter() if _local_tag(el.tag) == 't' and el.text] if is_elem is not None else []
        val_str = ''.join(parts)
        return {
            'cell_ref': ref,
            'row': row_n,
            'col': col_n,
            'raw_type': 'string',
            'value': val_str,
            'display': val_str,
            'formula': None,
            'editable': True,
            'readonly_reason': None,
            'expected_sha256': _text_sha256(f'string|{val_str}'),
        }

    if t_attr == 'str':
        val_str = (v_elem.text or '') if v_elem is not None else ''
        return {
            'cell_ref': ref,
            'row': row_n,
            'col': col_n,
            'raw_type': 'string',
            'value': val_str,
            'display': val_str,
            'formula': None,
            'editable': True,
            'readonly_reason': None,
            'expected_sha256': _text_sha256(f'string|{val_str}'),
        }

    if t_attr == 'b':
        raw_b = (v_elem.text or '0').strip() if v_elem is not None else '0'
        b_val = raw_b in ('1', 'true', 'TRUE')
        disp = 'TRUE' if b_val else 'FALSE'
        return {
            'cell_ref': ref,
            'row': row_n,
            'col': col_n,
            'raw_type': 'boolean',
            'value': b_val,
            'display': disp,
            'formula': None,
            'editable': True,
            'readonly_reason': None,
            'expected_sha256': _text_sha256(f'boolean|{disp}'),
        }

    raw_num = (v_elem.text or '').strip() if v_elem is not None else ''
    if not raw_num:
        return {
            'cell_ref': ref,
            'row': row_n,
            'col': col_n,
            'raw_type': 'empty',
            'value': None,
            'display': '',
            'formula': None,
            'editable': True,
            'readonly_reason': None,
            'expected_sha256': _text_sha256('empty|'),
        }
    if _OOXML_INT_LITERAL_RE.fullmatch(raw_num) and len(raw_num) <= _OOXML_NUMBER_MAX_LEN:
        num_val: Any = int(raw_num)
    else:
        try:
            num = float(raw_num)
            num_val = num if math.isfinite(num) else raw_num
        except ValueError:
            num_val = raw_num
    return {
        'cell_ref': ref,
        'row': row_n,
        'col': col_n,
        'raw_type': 'number',
        'value': num_val,
        'display': raw_num,
        'formula': None,
        'editable': True,
        'readonly_reason': None,
        'expected_sha256': _text_sha256(f'number|{raw_num}'),
    }


def _extract_xlsx_edit_model(by_name: Mapping[str, bytes], limits: OfficePatchLimits) -> Dict[str, Any]:
    shared_strings = _load_xlsx_shared_strings(by_name)
    sheets = _xlsx_workbook_sheets(by_name)
    out_sheets: List[Dict[str, Any]] = []
    total_cells = 0
    truncated = False
    for sh in sheets:
        s_root = _parse_xml_strict(by_name[sh['part_uri']], sh['part_uri'])
        merged_ranges = _xlsx_merged_ranges(s_root)
        cells: List[Dict[str, Any]] = []
        max_row = 0
        max_col = 0
        sheet_data = None
        for child in s_root:
            if _local_tag(child.tag) == 'sheetData':
                sheet_data = child
                break
        if sheet_data is not None:
            for row_el in sheet_data:
                if _local_tag(row_el.tag) != 'row':
                    continue
                for c_el in row_el:
                    if _local_tag(c_el.tag) != 'c':
                        continue
                    if total_cells >= limits.max_cells_in_model:
                        truncated = True
                        break
                    ref = (c_el.get('r') or '').strip().upper()
                    if not ref or not _CELL_REF_RE.match(ref):
                        continue
                    info = _inspect_xlsx_cell(c_el, shared_strings, merged_ranges)
                    info['target_id'] = f'xlsx:{sh["sheet_r_id"]}:{ref}'
                    cells.append(info)
                    max_row = max(max_row, info['row'])
                    max_col = max(max_col, info['col'])
                    total_cells += 1
                if truncated:
                    break
        out_sheets.append({
            'sheet_index': sh['sheet_index'],
            'sheet_r_id': sh['sheet_r_id'],
            'sheet_name': sh['sheet_name'],
            'part_uri': sh['part_uri'],
            'max_row': max_row,
            'max_col': max_col,
            'merged_ranges': [
                {'min_row': r1, 'max_row': r2, 'min_col': c1, 'max_col': c2}
                for (r1, r2, c1, c2) in merged_ranges
            ],
            'cells': cells,
        })
    return {
        'format': 'xlsx',
        'supported_operations': list(SUPPORTED_PATCH_OPERATIONS['xlsx']),
        'empty_cell_sha256': _text_sha256('empty|'),
        'truncated': truncated,
        'sheets': out_sheets,
    }


def _normalize_ooxml_number_literal(raw_val: Any) -> str:
    """Validate and serialize an OOXML `<v>` numeric literal without float truncation or invalid syntax."""
    if isinstance(raw_val, bool):
        raise OfficePatchError('office-patch-number-invalid')
    if isinstance(raw_val, int):
        num_str = str(raw_val)
        if len(num_str) > _OOXML_NUMBER_MAX_LEN:
            raise OfficePatchError('office-patch-number-invalid')
        return num_str
    if isinstance(raw_val, float):
        if not math.isfinite(raw_val):
            raise OfficePatchError('office-patch-number-non-finite')
        num_str = repr(raw_val)
        if len(num_str) > _OOXML_NUMBER_MAX_LEN or _OOXML_NUMBER_LITERAL_RE.fullmatch(num_str) is None:
            raise OfficePatchError('office-patch-number-invalid')
        return num_str
    if isinstance(raw_val, str):
        s = raw_val.strip()
        if not s or len(s) > _OOXML_NUMBER_MAX_LEN:
            raise OfficePatchError('office-patch-number-invalid')
        if s.lower() in _OOXML_NON_FINITE_TOKENS:
            raise OfficePatchError('office-patch-number-non-finite')
        if _OOXML_NUMBER_LITERAL_RE.fullmatch(s) is None:
            raise OfficePatchError('office-patch-number-invalid')
        try:
            dec = Decimal(s)
        except InvalidOperation as exc:
            raise OfficePatchError('office-patch-number-invalid') from exc
        if not dec.is_finite():
            raise OfficePatchError('office-patch-number-non-finite')
        if dec != 0 and abs(dec.adjusted()) > _OOXML_NUMBER_MAX_ABS_EXP:
            raise OfficePatchError('office-patch-number-non-finite')
        try:
            if not math.isfinite(float(dec)):
                raise OfficePatchError('office-patch-number-non-finite')
        except OverflowError as exc:
            raise OfficePatchError('office-patch-number-non-finite') from exc
        return s
    raise OfficePatchError('office-patch-number-invalid')


def _apply_xlsx_ops(
    by_name: Mapping[str, bytes],
    operations: Sequence[Mapping[str, Any]],
    limits: OfficePatchLimits,
) -> Tuple[Dict[str, bytes], Set[str], Dict[str, Any]]:
    shared_strings = _load_xlsx_shared_strings(by_name)
    sheets = _xlsx_workbook_sheets(by_name)
    sheets_by_rid = {s['sheet_r_id']: s for s in sheets}

    # Parse only touched sheets, preserving untouched sheets verbatim
    parsed_sheets: Dict[str, Tuple[ET.Element, List[Tuple[int, int, int, int]]]] = {}
    seen_targets: Set[str] = set()
    updated_cells: List[str] = []

    for op in operations:
        op_kind = str(op.get('op') or '').strip()
        if op_kind != 'xlsx_set_cell':
            raise OfficePatchError('office-patch-unsupported-op', op_kind)
        sheet_r_id = str(op.get('sheet_r_id') or '').strip()
        cell_ref = str(op.get('cell_ref') or '').strip().upper()
        if sheet_r_id not in sheets_by_rid:
            raise OfficePatchError('office-patch-sheet-not-found', sheet_r_id, status_code=404)
        row_n, col_n = _parse_cell_ref(cell_ref)
        target_key = f'{sheet_r_id}:{cell_ref}'
        if target_key in seen_targets:
            raise OfficePatchError('office-patch-duplicate-target', target_key)
        seen_targets.add(target_key)

        val_type = str(op.get('value_type') or 'string').strip().lower()
        if val_type not in ('string', 'number', 'boolean', 'empty'):
            raise OfficePatchError('office-patch-invalid-value-type', val_type)
        raw_val = op.get('value')
        if val_type == 'string':
            if not isinstance(raw_val, str):
                raise OfficePatchError('office-patch-value-must-be-string')
            if len(raw_val) > limits.max_text_chars:
                raise OfficePatchError('office-patch-text-too-long')
        elif val_type == 'number':
            num_str = _normalize_ooxml_number_literal(raw_val)
        elif val_type == 'boolean':
            if isinstance(raw_val, bool):
                bool_val = raw_val
            elif isinstance(raw_val, str) and raw_val.strip().lower() in ('true', 'false', '1', '0'):
                bool_val = raw_val.strip().lower() in ('true', '1')
            else:
                raise OfficePatchError('office-patch-boolean-invalid')

        sh = sheets_by_rid[sheet_r_id]
        part_uri = sh['part_uri']
        if part_uri not in parsed_sheets:
            s_root = _parse_xml_strict(by_name[part_uri], part_uri)
            parsed_sheets[part_uri] = (s_root, _xlsx_merged_ranges(s_root))
        s_root, merged_ranges = parsed_sheets[part_uri]
        if _is_merged_non_master(row_n, col_n, merged_ranges):
            raise OfficePatchError('office-patch-merged-cell-forbidden', cell_ref, status_code=409)

        # Find or create <sheetData>
        sheet_data = None
        for child in s_root:
            if _local_tag(child.tag) == 'sheetData':
                sheet_data = child
                break
        if sheet_data is None:
            raise OfficePatchError('office-patch-xlsx-missing-sheetdata', part_uri)

        # Locate row element in sorted row order
        row_el = None
        insert_row_idx = len(sheet_data)
        for r_idx, existing_row in enumerate(list(sheet_data)):
            if _local_tag(existing_row.tag) != 'row':
                continue
            r_attr = (existing_row.get('r') or '').strip()
            if r_attr.isdigit():
                r_num = int(r_attr)
                if r_num == row_n:
                    row_el = existing_row
                    break
                if r_num > row_n:
                    insert_row_idx = r_idx
                    break
        if row_el is None:
            row_el = ET.Element(f'{{{NS_SPREADSHEET}}}row', {'r': str(row_n)})
            sheet_data.insert(insert_row_idx, row_el)

        # Locate cell element in sorted column order
        c_el = None
        insert_col_idx = len(row_el)
        for c_idx, existing_c in enumerate(list(row_el)):
            if _local_tag(existing_c.tag) != 'c':
                continue
            ex_ref = (existing_c.get('r') or '').strip().upper()
            if not ex_ref or not _CELL_REF_RE.match(ex_ref):
                continue
            _, ex_col = _parse_cell_ref(ex_ref)
            if ex_col == col_n:
                c_el = existing_c
                break
            if ex_col > col_n:
                insert_col_idx = c_idx
                break

        # Verify expected_sha256 & non-formula precondition
        expected_sha = op.get('expected_sha256')
        if c_el is not None:
            cur_info = _inspect_xlsx_cell(c_el, shared_strings, merged_ranges)
            if not cur_info['editable']:
                raise OfficePatchError(
                    'office-patch-target-readonly',
                    f'{cell_ref}:{cur_info["readonly_reason"]}',
                    status_code=409,
                )
            if expected_sha is not None and str(expected_sha) != cur_info['expected_sha256']:
                raise OfficePatchError('office-patch-target-sha-mismatch', cell_ref, status_code=409)
        else:
            empty_sha = _text_sha256('empty|')
            if expected_sha is not None and str(expected_sha) != empty_sha:
                raise OfficePatchError('office-patch-target-sha-mismatch', cell_ref, status_code=409)
            c_el = ET.Element(f'{{{NS_SPREADSHEET}}}c', {'r': cell_ref})
            row_el.insert(insert_col_idx, c_el)

        # Preserve style index `s` verbatim; clear only value/type children
        preserved_style = c_el.get('s')
        for child in list(c_el):
            c_el.remove(child)
        c_el.attrib.clear()
        c_el.set('r', cell_ref)
        if preserved_style is not None:
            c_el.set('s', preserved_style)

        if val_type == 'string':
            # Always write as literal inlineStr so user input starting with `=` can NEVER become a formula
            c_el.set('t', 'inlineStr')
            is_node = ET.SubElement(c_el, f'{{{NS_SPREADSHEET}}}is')
            t_node = ET.SubElement(is_node, f'{{{NS_SPREADSHEET}}}t')
            if raw_val != raw_val.strip() or '\n' in raw_val:
                t_node.set(f'{{{NS_XML}}}space', 'preserve')
            t_node.text = raw_val
        elif val_type == 'number':
            v_node = ET.SubElement(c_el, f'{{{NS_SPREADSHEET}}}v')
            v_node.text = num_str
        elif val_type == 'boolean':
            c_el.set('t', 'b')
            v_node = ET.SubElement(c_el, f'{{{NS_SPREADSHEET}}}v')
            v_node.text = '1' if bool_val else '0'
        # val_type == 'empty': leave cell with preserved style & no value child

        updated_cells.append(f'{sh["sheet_name"]}!{cell_ref}')

    modified: Dict[str, bytes] = {}
    removed: Set[str] = set()
    for part_uri, (s_root, _) in parsed_sheets.items():
        modified[part_uri] = _serialize_xml_preserving_namespaces(s_root, by_name[part_uri])

    # Mark workbook for full recalculation on open & remove stale calcChain cleanly
    if modified:
        wb_raw = by_name['xl/workbook.xml']
        wb_root = _parse_xml_strict(wb_raw, 'xl/workbook.xml')
        calc_pr = None
        for child in wb_root:
            if _local_tag(child.tag) == 'calcPr':
                calc_pr = child
                break
        if calc_pr is None:
            calc_pr = ET.SubElement(wb_root, f'{{{NS_SPREADSHEET}}}calcPr')
        calc_pr.set('fullCalcOnLoad', '1')
        modified['xl/workbook.xml'] = _serialize_xml_preserving_namespaces(wb_root, wb_raw)

        if 'xl/calcChain.xml' in by_name:
            removed.add('xl/calcChain.xml')
            # Remove relationship from xl/_rels/workbook.xml.rels
            rels_raw = by_name['xl/_rels/workbook.xml.rels']
            rels_root = _parse_xml_strict(rels_raw, 'xl/_rels/workbook.xml.rels')
            for rel in list(rels_root):
                if _local_tag(rel.tag) == 'Relationship' and 'calcchain' in (rel.get('Target') or '').lower():
                    rels_root.remove(rel)
            modified['xl/_rels/workbook.xml.rels'] = _serialize_xml_preserving_namespaces(rels_root, rels_raw)
            # Remove override from [Content_Types].xml
            ct_raw = by_name['[Content_Types].xml']
            ct_root = _parse_xml_strict(ct_raw, '[Content_Types].xml')
            for ov in list(ct_root):
                if _local_tag(ov.tag) == 'Override' and (ov.get('PartName') or '').lower() == '/xl/calcchain.xml':
                    ct_root.remove(ov)
            modified['[Content_Types].xml'] = _serialize_xml_preserving_namespaces(ct_root, ct_raw)

    return modified, removed, {'updated_cells': updated_cells}


# ── DOCX Edit Model & Patch ──────────────────────────────────────────────────

_DOCX_COMPLEX_TAGS = frozenset({
    'fldChar', 'instrText', 'fldSimple', 'hyperlink', 'bookmarkStart', 'bookmarkEnd',
    'ins', 'del', 'moveFrom', 'moveTo', 'drawing', 'pict', 'object', 'sdt',
    'commentRangeStart', 'commentRangeEnd', 'footnoteReference', 'endnoteReference',
    'oMath', 'oMathPara', 'smartTag', 'customXml',
})


def _docx_inspect_paragraph(p_el: ET.Element, p_idx: int) -> Dict[str, Any]:
    style_name = 'Normal'
    for child in p_el:
        if _local_tag(child.tag) == 'pPr':
            for sub in child:
                if _local_tag(sub.tag) == 'pStyle':
                    style_name = sub.get(f'{{{NS_WORD}}}val') or sub.get('val') or 'Normal'

    editable = True
    readonly_reason: Optional[str] = None
    run_rpr_sigs: Set[bytes] = set()
    texts: List[str] = []

    for elem in p_el.iter():
        lt = _local_tag(elem.tag)
        if lt in _DOCX_COMPLEX_TAGS:
            editable = False
            readonly_reason = f'complex-node:{lt}'
        elif lt == 't' and elem.text:
            texts.append(elem.text)

    if editable:
        for child in p_el:
            lt = _local_tag(child.tag)
            if lt == 'pPr':
                continue
            if lt != 'r':
                editable = False
                readonly_reason = f'unsupported-child:{lt}'
                break
            rpr_bytes = b''
            for sub in child:
                slt = _local_tag(sub.tag)
                if slt == 'rPr':
                    rpr_bytes = ET.tostring(sub, encoding='utf-8')
                elif slt not in ('t',):
                    editable = False
                    readonly_reason = f'unsupported-run-child:{slt}'
                    break
            if not editable:
                break
            run_rpr_sigs.add(rpr_bytes)
        if editable and len(run_rpr_sigs) > 1:
            editable = False
            readonly_reason = 'mixed-run-formatting'

    full_text = ''.join(texts)
    return {
        'target_id': f'docx:word/document.xml:p:{p_idx}',
        'part_uri': 'word/document.xml',
        'p_idx': p_idx,
        'style': style_name,
        'text': full_text,
        'editable': editable,
        'readonly_reason': readonly_reason,
        'expected_sha256': _text_sha256(full_text),
    }


def _docx_body_paragraphs(doc_root: ET.Element) -> List[ET.Element]:
    body = None
    for child in doc_root:
        if _local_tag(child.tag) == 'body':
            body = child
            break
    if body is None:
        raise OfficePatchError('office-patch-docx-missing-body')
    return [ch for ch in body if _local_tag(ch.tag) == 'p']


def _extract_docx_edit_model(by_name: Mapping[str, bytes]) -> Dict[str, Any]:
    raw = by_name.get('word/document.xml')
    if not raw:
        raise OfficePatchError('office-patch-docx-missing-document')
    doc_root = _parse_xml_strict(raw, 'word/document.xml')
    paragraphs = [
        _docx_inspect_paragraph(p_el, idx)
        for idx, p_el in enumerate(_docx_body_paragraphs(doc_root))
    ]
    return {
        'format': 'docx',
        'supported_operations': list(SUPPORTED_PATCH_OPERATIONS['docx']),
        'part_uri': 'word/document.xml',
        'paragraphs': paragraphs,
    }


def _apply_docx_ops(
    by_name: Mapping[str, bytes],
    operations: Sequence[Mapping[str, Any]],
    limits: OfficePatchLimits,
) -> Tuple[Dict[str, bytes], Set[str], Dict[str, Any]]:
    raw = by_name.get('word/document.xml')
    if not raw:
        raise OfficePatchError('office-patch-docx-missing-document')
    doc_root = _parse_xml_strict(raw, 'word/document.xml')
    body_ps = _docx_body_paragraphs(doc_root)
    seen: Set[int] = set()
    updated_indices: List[int] = []

    for op in operations:
        op_kind = str(op.get('op') or '').strip()
        if op_kind != 'docx_set_paragraph':
            raise OfficePatchError('office-patch-unsupported-op', op_kind)
        p_idx = op.get('p_idx')
        if not isinstance(p_idx, int) or isinstance(p_idx, bool) or p_idx < 0 or p_idx >= len(body_ps):
            raise OfficePatchError('office-patch-paragraph-out-of-range', str(p_idx), status_code=404)
        if p_idx in seen:
            raise OfficePatchError('office-patch-duplicate-target', f'p:{p_idx}')
        seen.add(p_idx)
        new_text = op.get('text')
        if not isinstance(new_text, str):
            raise OfficePatchError('office-patch-text-must-be-string')
        if len(new_text) > limits.max_text_chars:
            raise OfficePatchError('office-patch-text-too-long')
        if '\n' in new_text or '\r' in new_text:
            raise OfficePatchError('office-patch-docx-paragraph-newline-unsupported')

        p_el = body_ps[p_idx]
        info = _docx_inspect_paragraph(p_el, p_idx)
        if not info['editable']:
            raise OfficePatchError(
                'office-patch-target-readonly',
                f'p:{p_idx}:{info["readonly_reason"]}',
                status_code=409,
            )
        expected_sha = op.get('expected_sha256')
        if expected_sha is not None and str(expected_sha) != info['expected_sha256']:
            raise OfficePatchError('office-patch-target-sha-mismatch', f'p:{p_idx}', status_code=409)

        # Preserve <w:pPr> and first run's <w:rPr> verbatim
        runs = [ch for ch in list(p_el) if _local_tag(ch.tag) == 'r']
        if runs:
            first_r = runs[0]
            for extra_r in runs[1:]:
                p_el.remove(extra_r)
            t_nodes = [ch for ch in list(first_r) if _local_tag(ch.tag) == 't']
            if t_nodes:
                first_t = t_nodes[0]
                for extra_t in t_nodes[1:]:
                    first_r.remove(extra_t)
            else:
                first_t = ET.SubElement(first_r, f'{{{NS_WORD}}}t')
            first_t.set(f'{{{NS_XML}}}space', 'preserve')
            first_t.text = new_text
        else:
            new_r = ET.SubElement(p_el, f'{{{NS_WORD}}}r')
            new_t = ET.SubElement(new_r, f'{{{NS_WORD}}}t')
            new_t.set(f'{{{NS_XML}}}space', 'preserve')
            new_t.text = new_text

        updated_indices.append(p_idx)

    modified = {'word/document.xml': _serialize_xml_preserving_namespaces(doc_root, raw)}
    return modified, set(), {'updated_paragraphs': updated_indices}


# ── PPTX Edit Model & Patch ──────────────────────────────────────────────────

_PPTX_COMPLEX_PARA_TAGS = frozenset({'fld', 'hlinkClick', 'hlinkMouseOver', 'math', 'br'})


def _pptx_presentation_slides(by_name: Mapping[str, bytes]) -> Tuple[ET.Element, List[Dict[str, Any]], bool]:
    pres_raw = by_name.get('ppt/presentation.xml')
    rels_raw = by_name.get('ppt/_rels/presentation.xml.rels')
    if not pres_raw or not rels_raw:
        raise OfficePatchError('office-patch-pptx-missing-presentation')
    pres_root = _parse_xml_strict(pres_raw, 'ppt/presentation.xml')
    rels = _parse_relationships(rels_raw, 'ppt/_rels/presentation.xml.rels')

    has_sections_or_custom = any(
        _local_tag(el.tag) in ('sectionLst', 'custShowLst') for el in pres_root.iter()
    )

    slides: List[Dict[str, Any]] = []
    sld_id_lst = None
    for child in pres_root:
        if _local_tag(child.tag) == 'sldIdLst':
            sld_id_lst = child
            break
    if sld_id_lst is not None:
        for sld_id_el in sld_id_lst:
            if _local_tag(sld_id_el.tag) != 'sldId':
                continue
            sid = (sld_id_el.get('id') or '').strip()
            rid = sld_id_el.get(f'{{{NS_REL_DOC}}}id') or sld_id_el.get('r:id') or ''
            if not sid or not rid or rid not in rels:
                continue
            _, target = rels[rid]
            part_uri = _norm_zip_target('ppt/presentation.xml', target)
            if part_uri not in by_name:
                continue
            # Resolve linked notesSlide via slide's own .rels (never assume filename index)
            notes_uri: Optional[str] = None
            s_rels_path = _rels_path_for_part(part_uri)
            if s_rels_path in by_name:
                s_rels = _parse_relationships(by_name[s_rels_path], s_rels_path)
                for _, (rtype, rtarget) in s_rels.items():
                    if rtype.endswith('/notesSlide'):
                        cand = _norm_zip_target(part_uri, rtarget)
                        if cand in by_name:
                            notes_uri = cand
                        break
            slides.append({
                'slide_index': len(slides) + 1,
                'slide_id': sid,
                'r_id': rid,
                'part_uri': part_uri,
                'notes_part_uri': notes_uri,
            })
    return pres_root, slides, not has_sections_or_custom


def _pptx_inspect_a_paragraph(a_p: ET.Element) -> Tuple[str, bool, Optional[str]]:
    editable = True
    reason: Optional[str] = None
    texts: List[str] = []
    rpr_sigs: Set[bytes] = set()

    for elem in a_p.iter():
        lt = _local_tag(elem.tag)
        if lt in _PPTX_COMPLEX_PARA_TAGS:
            editable = False
            reason = f'complex-node:{lt}'
        elif lt == 't' and elem.text:
            texts.append(elem.text)

    if editable:
        for child in a_p:
            lt = _local_tag(child.tag)
            if lt in ('pPr', 'endParaRPr'):
                continue
            if lt != 'r':
                editable = False
                reason = f'unsupported-child:{lt}'
                break
            rpr_bytes = b''
            for sub in child:
                slt = _local_tag(sub.tag)
                if slt == 'rPr':
                    rpr_bytes = ET.tostring(sub, encoding='utf-8')
                elif slt != 't':
                    editable = False
                    reason = f'unsupported-run-child:{slt}'
                    break
            if not editable:
                break
            rpr_sigs.add(rpr_bytes)
        if editable and len(rpr_sigs) > 1:
            editable = False
            reason = 'mixed-run-formatting'

    return ''.join(texts), editable, reason


def _pptx_iter_text_shapes(root: ET.Element) -> List[Tuple[str, str, str, ET.Element]]:
    """Return `[(shape_id, shape_name, placeholder_type, txBody_el)]` for direct shapes in spTree."""
    out: List[Tuple[str, str, str, ET.Element]] = []
    for sp in root.iter():
        if _local_tag(sp.tag) != 'sp':
            continue
        shape_id = ''
        shape_name = ''
        ph_type = 'textbox'
        tx_body = None
        for ch in sp:
            lt = _local_tag(ch.tag)
            if lt == 'nvSpPr':
                for sub in ch:
                    slt = _local_tag(sub.tag)
                    if slt == 'cNvPr':
                        shape_id = (sub.get('id') or '').strip()
                        shape_name = (sub.get('name') or '').strip()
                    elif slt == 'nvPr':
                        for nv in sub:
                            if _local_tag(nv.tag) == 'ph':
                                ph_type = (nv.get('type') or 'body').strip()
            elif lt == 'txBody':
                tx_body = ch
        if shape_id and tx_body is not None:
            out.append((shape_id, shape_name, ph_type, tx_body))
    return out


def _pptx_extract_notes_info(by_name: Mapping[str, bytes], slide_id: str, notes_uri: Optional[str]) -> Optional[Dict[str, Any]]:
    if not notes_uri or notes_uri not in by_name:
        return None
    n_root = _parse_xml_strict(by_name[notes_uri], notes_uri)
    for shape_id, _, ph_type, tx_body in _pptx_iter_text_shapes(n_root):
        if ph_type != 'body':
            continue
        a_ps = [ch for ch in tx_body if _local_tag(ch.tag) == 'p']
        lines: List[str] = []
        editable = True
        reason: Optional[str] = None
        for a_p in a_ps:
            txt, ok, rsn = _pptx_inspect_a_paragraph(a_p)
            lines.append(txt)
            if not ok:
                editable = False
                reason = rsn
        joined = '\n'.join(lines)
        return {
            'target_id': f'pptx:{slide_id}:notes:{shape_id}',
            'part_uri': notes_uri,
            'shape_id': shape_id,
            'text': joined,
            'editable': editable,
            'readonly_reason': reason,
            'expected_sha256': _text_sha256(joined),
        }
    return None


def _extract_pptx_edit_model(by_name: Mapping[str, bytes]) -> Dict[str, Any]:
    _, slides, can_reorder = _pptx_presentation_slides(by_name)
    out_slides: List[Dict[str, Any]] = []
    for sl in slides:
        s_root = _parse_xml_strict(by_name[sl['part_uri']], sl['part_uri'])
        elements: List[Dict[str, Any]] = []
        slide_title = ''
        for shape_id, shape_name, ph_type, tx_body in _pptx_iter_text_shapes(s_root):
            if ph_type in ('sldNum', 'dt', 'ftr'):
                continue
            a_ps = [ch for ch in tx_body if _local_tag(ch.tag) == 'p']
            for p_idx, a_p in enumerate(a_ps):
                txt, editable, reason = _pptx_inspect_a_paragraph(a_p)
                if not slide_title and ph_type in ('ctrTitle', 'title') and txt.strip():
                    slide_title = txt.strip()
                elements.append({
                    'target_id': f'pptx:{sl["slide_id"]}:sp:{shape_id}:p:{p_idx}',
                    'slide_id': sl['slide_id'],
                    'part_uri': sl['part_uri'],
                    'shape_id': shape_id,
                    'shape_name': shape_name,
                    'placeholder_type': ph_type,
                    'p_idx': p_idx,
                    'text': txt,
                    'editable': editable,
                    'readonly_reason': reason,
                    'expected_sha256': _text_sha256(txt),
                })
        notes_info = _pptx_extract_notes_info(by_name, sl['slide_id'], sl['notes_part_uri'])
        out_slides.append({
            'slide_index': sl['slide_index'],
            'slide_id': sl['slide_id'],
            'part_uri': sl['part_uri'],
            'title': slide_title or f'Slide {sl["slide_index"]}',
            'elements': elements,
            'notes': notes_info,
        })
    return {
        'format': 'pptx',
        'supported_operations': list(SUPPORTED_PATCH_OPERATIONS['pptx']),
        'can_reorder_slides': can_reorder,
        'slides': out_slides,
    }


def _set_a_paragraph_text(a_p: ET.Element, new_text: str) -> None:
    runs = [ch for ch in list(a_p) if _local_tag(ch.tag) == 'r']
    if runs:
        first_r = runs[0]
        for extra_r in runs[1:]:
            a_p.remove(extra_r)
        t_nodes = [ch for ch in list(first_r) if _local_tag(ch.tag) == 't']
        if t_nodes:
            first_t = t_nodes[0]
            for extra_t in t_nodes[1:]:
                first_r.remove(extra_t)
        else:
            first_t = ET.SubElement(first_r, f'{{{NS_DRAWING}}}t')
        first_t.text = new_text
    else:
        # Insert run before endParaRPr if present
        end_pr_idx = None
        for idx, ch in enumerate(list(a_p)):
            if _local_tag(ch.tag) == 'endParaRPr':
                end_pr_idx = idx
                break
        new_r = ET.Element(f'{{{NS_DRAWING}}}r')
        new_t = ET.SubElement(new_r, f'{{{NS_DRAWING}}}t')
        new_t.text = new_text
        if end_pr_idx is not None:
            a_p.insert(end_pr_idx, new_r)
        else:
            a_p.append(new_r)


def _apply_pptx_ops(
    by_name: Mapping[str, bytes],
    operations: Sequence[Mapping[str, Any]],
    limits: OfficePatchLimits,
) -> Tuple[Dict[str, bytes], Set[str], Dict[str, Any]]:
    pres_root, slides, can_reorder = _pptx_presentation_slides(by_name)
    slides_by_id = {s['slide_id']: s for s in slides}
    parsed_parts: Dict[str, ET.Element] = {}
    pres_modified = False
    seen_targets: Set[str] = set()
    updated_items: List[str] = []

    for op in operations:
        op_kind = str(op.get('op') or '').strip()
        if op_kind == 'pptx_set_text':
            slide_id = str(op.get('slide_id') or '').strip()
            shape_id = str(op.get('shape_id') or '').strip()
            p_idx = op.get('p_idx')
            new_text = op.get('text')
            if slide_id not in slides_by_id:
                raise OfficePatchError('office-patch-slide-not-found', slide_id, status_code=404)
            if not isinstance(p_idx, int) or isinstance(p_idx, bool) or p_idx < 0:
                raise OfficePatchError('office-patch-invalid-p-idx')
            if not isinstance(new_text, str) or len(new_text) > limits.max_text_chars:
                raise OfficePatchError('office-patch-invalid-text')
            if '\n' in new_text or '\r' in new_text:
                raise OfficePatchError('office-patch-pptx-paragraph-newline-unsupported')
            tkey = f'text:{slide_id}:{shape_id}:{p_idx}'
            if tkey in seen_targets:
                raise OfficePatchError('office-patch-duplicate-target', tkey)
            seen_targets.add(tkey)

            part_uri = slides_by_id[slide_id]['part_uri']
            if part_uri not in parsed_parts:
                parsed_parts[part_uri] = _parse_xml_strict(by_name[part_uri], part_uri)
            s_root = parsed_parts[part_uri]
            target_tx = None
            for sid_s, _, _, tx_body in _pptx_iter_text_shapes(s_root):
                if sid_s == shape_id:
                    target_tx = tx_body
                    break
            if target_tx is None:
                raise OfficePatchError('office-patch-shape-not-found', shape_id, status_code=404)
            a_ps = [ch for ch in target_tx if _local_tag(ch.tag) == 'p']
            if p_idx >= len(a_ps):
                raise OfficePatchError('office-patch-paragraph-out-of-range', str(p_idx), status_code=404)
            a_p = a_ps[p_idx]
            cur_txt, editable, reason = _pptx_inspect_a_paragraph(a_p)
            if not editable:
                raise OfficePatchError('office-patch-target-readonly', f'{tkey}:{reason}', status_code=409)
            expected_sha = op.get('expected_sha256')
            if expected_sha is not None and str(expected_sha) != _text_sha256(cur_txt):
                raise OfficePatchError('office-patch-target-sha-mismatch', tkey, status_code=409)
            _set_a_paragraph_text(a_p, new_text)
            updated_items.append(tkey)

        elif op_kind == 'pptx_set_notes':
            slide_id = str(op.get('slide_id') or '').strip()
            new_text = op.get('text')
            if slide_id not in slides_by_id:
                raise OfficePatchError('office-patch-slide-not-found', slide_id, status_code=404)
            if not isinstance(new_text, str) or len(new_text) > limits.max_text_chars:
                raise OfficePatchError('office-patch-invalid-text')
            tkey = f'notes:{slide_id}'
            if tkey in seen_targets:
                raise OfficePatchError('office-patch-duplicate-target', tkey)
            seen_targets.add(tkey)

            notes_uri = slides_by_id[slide_id]['notes_part_uri']
            if not notes_uri or notes_uri not in by_name:
                raise OfficePatchError('office-patch-notes-part-missing', slide_id, status_code=404)
            if notes_uri not in parsed_parts:
                parsed_parts[notes_uri] = _parse_xml_strict(by_name[notes_uri], notes_uri)
            n_root = parsed_parts[notes_uri]
            notes_tx = None
            for _, _, ph_type, tx_body in _pptx_iter_text_shapes(n_root):
                if ph_type == 'body':
                    notes_tx = tx_body
                    break
            if notes_tx is None:
                raise OfficePatchError('office-patch-notes-body-missing', slide_id, status_code=404)
            a_ps = [ch for ch in list(notes_tx) if _local_tag(ch.tag) == 'p']
            cur_lines: List[str] = []
            for a_p in a_ps:
                txt, editable, reason = _pptx_inspect_a_paragraph(a_p)
                if not editable:
                    raise OfficePatchError('office-patch-target-readonly', f'{tkey}:{reason}', status_code=409)
                cur_lines.append(txt)
            expected_sha = op.get('expected_sha256')
            if expected_sha is not None and str(expected_sha) != _text_sha256('\n'.join(cur_lines)):
                raise OfficePatchError('office-patch-target-sha-mismatch', tkey, status_code=409)

            new_lines = new_text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
            template_p = a_ps[0] if a_ps else None
            for old_p in a_ps:
                notes_tx.remove(old_p)
            for line in new_lines:
                if template_p is not None:
                    cloned = ET.fromstring(ET.tostring(template_p, encoding='utf-8'))
                    _set_a_paragraph_text(cloned, line)
                    notes_tx.append(cloned)
                else:
                    np = ET.SubElement(notes_tx, f'{{{NS_DRAWING}}}p')
                    _set_a_paragraph_text(np, line)
            updated_items.append(tkey)

        elif op_kind == 'pptx_reorder_slides':
            if not can_reorder:
                raise OfficePatchError('office-patch-reorder-unsupported-sections', status_code=409)
            if 'reorder' in seen_targets:
                raise OfficePatchError('office-patch-duplicate-target', 'reorder')
            seen_targets.add('reorder')
            order = op.get('slide_ids')
            if not isinstance(order, list) or not all(isinstance(x, str) for x in order):
                raise OfficePatchError('office-patch-invalid-slide-order')
            expected_ids = [s['slide_id'] for s in slides]
            if len(order) != len(expected_ids) or set(order) != set(expected_ids):
                raise OfficePatchError('office-patch-slide-order-permutation-mismatch', status_code=409)
            sld_id_lst = None
            for child in pres_root:
                if _local_tag(child.tag) == 'sldIdLst':
                    sld_id_lst = child
                    break
            if sld_id_lst is None:
                raise OfficePatchError('office-patch-missing-sldidlst')
            el_by_id = {
                (el.get('id') or '').strip(): el
                for el in list(sld_id_lst)
                if _local_tag(el.tag) == 'sldId'
            }
            for el in list(sld_id_lst):
                sld_id_lst.remove(el)
            for sid in order:
                sld_id_lst.append(el_by_id[sid])
            pres_modified = True
            updated_items.append('reorder:' + ','.join(order))
        else:
            raise OfficePatchError('office-patch-unsupported-op', op_kind)

    modified: Dict[str, bytes] = {}
    for part_uri, root_el in parsed_parts.items():
        modified[part_uri] = _serialize_xml_preserving_namespaces(root_el, by_name[part_uri])
    if pres_modified:
        modified['ppt/presentation.xml'] = _serialize_xml_preserving_namespaces(
            pres_root, by_name['ppt/presentation.xml']
        )
    return modified, set(), {'updated_items': updated_items}


# ── Public Entrypoints ───────────────────────────────────────────────────────

def extract_office_edit_model(
    source_bytes: bytes,
    fmt: str,
    *,
    limits: Optional[OfficePatchLimits] = None,
) -> Dict[str, Any]:
    """Extract a version-bound, stable-locator edit model directly from raw OOXML bytes."""
    lim = limits or OfficePatchLimits()
    if fmt not in SUPPORTED_PATCH_OPERATIONS:
        raise OfficePatchError('office-patch-unsupported-format', fmt)
    _, by_name = _read_and_validate_zip(source_bytes, lim)
    if fmt == 'xlsx':
        return _extract_xlsx_edit_model(by_name, lim)
    if fmt == 'docx':
        return _extract_docx_edit_model(by_name)
    if fmt == 'pptx':
        return _extract_pptx_edit_model(by_name)
    raise OfficePatchError('office-patch-unsupported-format', fmt)


def apply_office_patch(
    source_bytes: bytes,
    fmt: str,
    operations: Sequence[Mapping[str, Any]],
    *,
    limits: Optional[OfficePatchLimits] = None,
) -> OfficePatchResult:
    """Atomically apply bounded structural edits to OOXML bytes, preserving untouched parts verbatim."""
    lim = limits or OfficePatchLimits()
    if fmt not in SUPPORTED_PATCH_OPERATIONS:
        raise OfficePatchError('office-patch-unsupported-format', fmt)
    if not isinstance(operations, Sequence) or isinstance(operations, (str, bytes)) or not operations:
        raise OfficePatchError('office-patch-operations-required')
    if len(operations) > lim.max_operations:
        raise OfficePatchError('office-patch-too-many-operations', str(len(operations)))

    entries, by_name = _read_and_validate_zip(source_bytes, lim)
    if fmt == 'xlsx':
        modified, removed, summary = _apply_xlsx_ops(by_name, operations, lim)
    elif fmt == 'docx':
        modified, removed, summary = _apply_docx_ops(by_name, operations, lim)
    elif fmt == 'pptx':
        modified, removed, summary = _apply_pptx_ops(by_name, operations, lim)
    else:
        raise OfficePatchError('office-patch-unsupported-format', fmt)

    out_bytes = _rebuild_zip(entries, modified, removed, lim)
    # Post-write OPC integrity verification: re-read output zip cleanly
    _read_and_validate_zip(out_bytes, lim)
    return OfficePatchResult(
        raw_bytes=out_bytes,
        sha256=hashlib.sha256(out_bytes).hexdigest(),
        applied_count=len(operations),
        modified_parts=tuple(sorted(modified.keys())),
        summary=summary,
    )
