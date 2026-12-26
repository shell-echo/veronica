"""Pure-stdlib hardened OOXML PPTX presentation scene extractor.

Zero external dependencies (Python 3.14+ stdlib only).

Security invariants:
  - Pre-ZipFile raw EOCD / ZIP64 EOCD inspection enforces archive size, central
    directory size, and member count bounds BEFORE `zipfile.ZipFile` parses the
    central directory.
  - Per-member uncompressed size cap, total XML extraction budget, compression
    ratio bomb guard, and strict POSIX path normalization fail closed.
  - Strict BOM-aware UTF-8 / UTF-16 decoding rejects invalid/unsupported
    encodings and scans decoded text for `<!DOCTYPE` / `<!ENTITY` /
    `<?xml-stylesheet` BEFORE XML parsing with hard depth and node count caps.
  - Slide order is resolved authoritatively via `ppt/presentation.xml` `p:sldIdLst`
    and `ppt/_rels/presentation.xml.rels` (never inferred from slide filenames).
  - External relationships (`TargetMode="External"`) are rejected fail-closed;
    only internal slide-jump hotspots (`ppaction://hlinksldjump` and built-in
    slide jumps) targeting verified visible rendered pages are emitted.
  - When `public_projection=True`, speaker notes are stripped (`""`), hidden
    slides (`show="0"`) are completely omitted, and all outputs are clamped
    strictly to `[1, visible_count]` within `max_pages`.
"""

from __future__ import annotations

import io
import posixpath
import re
import struct
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile, ZipInfo
import zlib


CURRENT_SCENE_SCHEMA_VERSION = 1

# Hard pre-ZipFile & extraction security budgets
MAX_ARCHIVE_BYTES = 100 * 1024 * 1024       # 100 MiB
MAX_CENTRAL_DIR_BYTES = 4 * 1024 * 1024     # 4 MiB
MAX_ZIP_MEMBERS = 2_000
MAX_XML_MEMBER_BYTES = 1 * 1024 * 1024      # 1 MiB per XML/rels member
MAX_TOTAL_XML_BYTES = 8 * 1024 * 1024       # 8 MiB total extracted XML budget
RATIO_GUARD_MIN_BYTES = 64 * 1024           # Enforce 100x guard for members > 64 KiB
MAX_COMPRESSION_RATIO = 100.0
MAX_XML_DEPTH = 64
MAX_XML_NODES = 50_000

# Per-slide semantic output bounds
MAX_TITLE_CHARS = 300
MAX_NOTES_CHARS = 4_000
MAX_LABEL_CHARS = 120
MAX_STEPS_PER_SLIDE = 64
MAX_EFFECTS_PER_SLIDE = 128
MAX_HOTSPOTS_PER_SLIDE = 64
DEFAULT_SLIDE_CX = 12_192_000  # 16:9 widescreen (13.333 in in EMU)
DEFAULT_SLIDE_CY = 6_858_000   # 7.5 in in EMU

_CD_FILE_HEADER_SIG = b'PK\x01\x02'
_EOCD_SIG = b'PK\x05\x06'
_ZIP64_LOCATOR_SIG = b'PK\x06\x07'
_ZIP64_EOCD_SIG = b'PK\x06\x06'
_MAX_EOCD_SEARCH = 65_535 + 22

_XML_FORBIDDEN_TEXT_RE = re.compile(
    r'<!\s*(?:DOCTYPE|ENTITY)\b|<\?xml-stylesheet\b',
    re.IGNORECASE,
)
_XML_DECL_ENC_RE = re.compile(
    r'^\s*<\?xml\b[^>]*\bencoding\s*=\s*["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_DECORATIVE_PH_TYPES = frozenset(('sldnum', 'ftr', 'dt', 'hdr'))
_TITLE_PH_TYPES = frozenset(('title', 'ctrtitle'))
_NUMERIC_ONLY_RE = re.compile(r'^\s*\d{1,4}\s*(?:/\s*\d{1,4})?\s*\Z')

_MODEL3D_EXTS = ('.glb', '.gltf', '.obj', '.fbx', '.3mf', '.usdz', '.ply', '.stl')
_VIDEO_EXTS = ('.mp4', '.mov', '.webm', '.wmv', '.avi', '.mkv', '.m4v', '.mpg', '.mpeg')
_AUDIO_EXTS = ('.mp3', '.wav', '.m4a', '.ogg', '.wma', '.aac', '.flac', '.opus')

_TRANSITION_KIND_MAP: Mapping[str, str] = {
    'morph': 'morph',
    'fade': 'fade',
    'dissolve': 'fade',
    'blinds': 'fade',
    'checker': 'fade',
    'comb': 'fade',
    'strips': 'fade',
    'wedge': 'fade',
    'wheel': 'fade',
    'randombar': 'fade',
    'newsflash': 'fade',
    'plus': 'fade',
    'diamond': 'fade',
    'circle': 'fade',
    'push': 'push',
    'wipe': 'wipe',
    'split': 'split',
    'cover': 'cover',
    'pull': 'cover',
    'uncover': 'cover',
    'zoom': 'zoom',
    'cut': 'cut',
}

_DIRECTION_MAP: Mapping[str, str] = {
    'l': 'left',
    'r': 'right',
    'u': 'up',
    'd': 'down',
    'lu': 'left',
    'ld': 'left',
    'ru': 'right',
    'rd': 'right',
    'in': 'in',
    'out': 'out',
    'horz': 'horizontal',
    'vert': 'vertical',
}

_SPEED_MS_MAP: Mapping[str, int] = {
    'fast': 350,
    'med': 600,
    'slow': 1000,
}

_ENTRANCE_PRESET_MAP: Mapping[int, str] = {
    1: 'appear',
    2: 'fly_in',
    10: 'fade',
    12: 'float_in',
    16: 'split',
    22: 'wipe',
    53: 'zoom',
}

_EMPHASIS_PRESET_MAP: Mapping[int, str] = {
    2: 'highlight',
    6: 'grow_shrink',
    8: 'spin',
    26: 'pulse',
}

_EXIT_PRESET_MAP: Mapping[int, str] = {
    1: 'disappear',
    2: 'fly_out',
    10: 'fade_out',
    16: 'split_out',
    22: 'wipe_out',
    53: 'zoom_out',
}


class PresentationSceneError(ValueError):
    """Fail-closed presentation scene extraction error."""

    def __init__(self, code: str, detail: str = '', *, status_code: int = 400) -> None:
        self.code = code
        self.detail = detail
        self.status_code = int(status_code)
        super().__init__(f'{code}:{detail}' if detail else code)


# ── Pre-ZipFile Raw EOCD / ZIP64 Bounds Validation (P1-05) ──────────────────

def validate_zip_eocd_pre_parse(
    data: bytes,
    *,
    max_archive_bytes: int = MAX_ARCHIVE_BYTES,
    max_cd_bytes: int = MAX_CENTRAL_DIR_BYTES,
    max_members: int = MAX_ZIP_MEMBERS,
) -> Tuple[int, int, int]:
    """Validate ZIP / ZIP64 EOCD & Central Directory bounds BEFORE calling `zipfile.ZipFile`.

    Returns `(entries_total, cd_size, cd_offset)` on success, or raises `PresentationSceneError`.
    """
    n = len(data)
    if n == 0 or n > max_archive_bytes:
        raise PresentationSceneError('pptx-archive-size-exceeded', str(n), status_code=400)
    if n < 22 or not data.startswith((b'PK\x03\x04', _EOCD_SIG)):
        raise PresentationSceneError('pptx-invalid-zip-magic', status_code=400)

    # Locate the authentic EOCD record from the end of the archive
    search_start = max(0, n - _MAX_EOCD_SEARCH)
    eocd_pos = -1
    cursor = n - 22
    while cursor >= search_start:
        pos = data.rfind(_EOCD_SIG, search_start, cursor + 4)
        if pos < 0:
            break
        comment_len = struct.unpack_from('<H', data, pos + 20)[0]
        if pos + 22 + comment_len == n:
            eocd_pos = pos
            break
        cursor = pos - 1

    if eocd_pos < 0:
        raise PresentationSceneError('pptx-missing-or-malformed-eocd', status_code=400)

    disk_no, cd_disk, entries_disk, entries_total, cd_size, cd_offset, _ = struct.unpack_from(
        '<HHHHIIH', data, eocd_pos + 4
    )
    if disk_no != 0 and disk_no != 0xFFFF:
        raise PresentationSceneError('pptx-multidisk-zip-unsupported', status_code=400)
    if cd_disk != 0 and cd_disk != 0xFFFF:
        raise PresentationSceneError('pptx-multidisk-zip-unsupported', status_code=400)

    needs_zip64 = (
        entries_disk == 0xFFFF
        or entries_total == 0xFFFF
        or cd_size == 0xFFFFFFFF
        or cd_offset == 0xFFFFFFFF
        or disk_no == 0xFFFF
        or cd_disk == 0xFFFF
    )
    has_zip64_locator = eocd_pos >= 20 and data[eocd_pos - 20 : eocd_pos - 16] == _ZIP64_LOCATOR_SIG

    ecd_location = eocd_pos
    if has_zip64_locator:
        z64_disk, z64_eocd_offset, z64_total_disks = struct.unpack_from('<IQI', data, eocd_pos - 16)
        if z64_disk != 0 or z64_total_disks > 1:
            raise PresentationSceneError('pptx-multidisk-zip64-unsupported', status_code=400)
        if z64_eocd_offset + 56 > eocd_pos - 20:
            raise PresentationSceneError('pptx-malformed-zip64-eocd-offset', status_code=400)
        if data[z64_eocd_offset : z64_eocd_offset + 4] != _ZIP64_EOCD_SIG:
            raise PresentationSceneError('pptx-malformed-zip64-eocd-signature', status_code=400)
        z64_rec_size = struct.unpack_from('<Q', data, z64_eocd_offset + 4)[0]
        if z64_rec_size < 44 or z64_eocd_offset + 12 + z64_rec_size != eocd_pos - 20:
            raise PresentationSceneError('pptx-malformed-zip64-eocd-size', status_code=400)
        z64_entries_disk, z64_entries_total, z64_cd_size, z64_cd_offset = struct.unpack_from(
            '<QQQQ', data, z64_eocd_offset + 24
        )
        entries_disk = z64_entries_disk
        entries_total = z64_entries_total
        cd_size = z64_cd_size
        cd_offset = z64_cd_offset
        ecd_location = int(z64_eocd_offset)
    elif needs_zip64:
        raise PresentationSceneError('pptx-zip64-locator-missing', status_code=400)

    if entries_total > max_members or entries_disk > max_members:
        raise PresentationSceneError(
            'pptx-zip-member-limit-exceeded',
            f'{entries_total}>{max_members}',
            status_code=400,
        )
    if cd_size > max_cd_bytes:
        raise PresentationSceneError(
            'pptx-zip-cd-size-limit-exceeded',
            f'{cd_size}>{max_cd_bytes}',
            status_code=400,
        )
    if cd_offset > ecd_location or cd_offset + cd_size > ecd_location:
        raise PresentationSceneError('pptx-zip-cd-out-of-bounds', status_code=400)

    # Reject prepended/concatenated ZIP polyglots (`concat != 0` in Python zipfile._handle_prepended_data)
    # so the Central Directory slice walked here is guaranteed byte-for-byte identical to `zipfile.ZipFile`.
    concat = int(ecd_location) - int(cd_size) - int(cd_offset)
    if concat != 0:
        raise PresentationSceneError(
            'pptx-zip-prepended-or-misaligned-cd',
            f'concat={concat}',
            status_code=400,
        )

    # Bounded linear walk of raw Central Directory headers (`PK\x01\x02`) BEFORE `zipfile.ZipFile`.
    # Defeats spoofed EOCD member counts (e.g., declaring 1 entry while packing 2,001+ CD headers).
    pos = int(cd_offset)
    cd_end = pos + int(cd_size)
    actual_entries = 0
    while pos < cd_end:
        if actual_entries >= max_members:
            raise PresentationSceneError(
                'pptx-zip-member-limit-exceeded',
                f'>{max_members}',
                status_code=400,
            )
        if pos + 46 > cd_end:
            raise PresentationSceneError('pptx-zip-cd-truncated-header', status_code=400)
        if data[pos : pos + 4] != _CD_FILE_HEADER_SIG:
            raise PresentationSceneError('pptx-zip-cd-invalid-signature', status_code=400)
        fname_len, extra_len, comment_len = struct.unpack_from('<HHH', data, pos + 28)
        next_pos = pos + 46 + fname_len + extra_len + comment_len
        if next_pos > cd_end:
            raise PresentationSceneError('pptx-zip-cd-entry-out-of-bounds', status_code=400)
        actual_entries += 1
        pos = next_pos

    if actual_entries != int(entries_total) or actual_entries != int(entries_disk):
        raise PresentationSceneError(
            'pptx-zip-cd-count-mismatch',
            f'actual={actual_entries},declared={entries_total}',
            status_code=400,
        )

    return int(actual_entries), int(cd_size), int(cd_offset)


# ── Strict Path Normalization, Bounded Member Read & Post-Decode XML Safety ──

def _normalize_zip_member_name(name: str) -> str:
    if not name or '\\' in name or name.startswith('/') or '\x00' in name:
        raise PresentationSceneError('pptx-unsafe-zip-path', name, status_code=400)
    parts = name.split('/')
    if any(p == '..' for p in parts):
        raise PresentationSceneError('pptx-unsafe-zip-path', name, status_code=400)
    return name


def _resolve_rel_target(base_part: str, target: str) -> str:
    t = str(target or '').strip()
    if not t or '\\' in t or '\x00' in t:
        raise PresentationSceneError('pptx-unsafe-rel-target', t, status_code=400)
    if t.startswith('/'):
        norm = posixpath.normpath(t.lstrip('/'))
    else:
        base_dir = posixpath.dirname(base_part)
        norm = posixpath.normpath(posixpath.join(base_dir, t))
    if norm in ('', '.') or norm.startswith('../') or norm == '..' or norm.startswith('/'):
        raise PresentationSceneError('pptx-unsafe-rel-target', t, status_code=400)
    return norm


def _decode_xml_strict(raw: bytes, part_name: str) -> str:
    """Decode XML strictly (UTF-8 / UTF-16 BOM-aware), then reject DOCTYPE/ENTITY after decoding."""
    if not raw:
        raise PresentationSceneError('pptx-empty-xml', part_name, status_code=400)

    # Reject UTF-32 BOMs explicitly (must check before UTF-16 LE BOM `\xff\xfe`)
    if raw.startswith((b'\xff\xfe\x00\x00', b'\x00\x00\xfe\xff')):
        raise PresentationSceneError('pptx-unsupported-xml-encoding', part_name, status_code=400)

    encoding_used: str
    try:
        if raw.startswith(b'\xef\xbb\xbf'):
            text = raw[3:].decode('utf-8')
            encoding_used = 'utf-8'
        elif raw.startswith((b'\xff\xfe', b'\xfe\xff')):
            text = raw.decode('utf-16')
            encoding_used = 'utf-16'
        elif raw[:4] == b'<\x00?\x00':
            text = raw.decode('utf-16-le')
            encoding_used = 'utf-16-le'
        elif raw[:4] == b'\x00<\x00?':
            text = raw.decode('utf-16-be')
            encoding_used = 'utf-16-be'
        else:
            if b'\x00' in raw:
                raise PresentationSceneError('pptx-invalid-xml-encoding', part_name, status_code=400)
            text = raw.decode('utf-8')
            encoding_used = 'utf-8'
    except UnicodeDecodeError as exc:
        raise PresentationSceneError('pptx-invalid-xml-encoding', part_name, status_code=400) from exc

    if '\x00' in text:
        raise PresentationSceneError('pptx-invalid-xml-nul', part_name, status_code=400)

    # Enforce declared encoding consistency with UTF-8 / UTF-16 / ASCII only
    m_enc = _XML_DECL_ENC_RE.match(text)
    if m_enc is not None:
        decl = m_enc.group(1).strip().lower()
        allowed_decls = (
            {'utf-8', 'utf8', 'us-ascii', 'ascii'}
            if encoding_used == 'utf-8'
            else {'utf-16', 'utf16', 'utf-16le', 'utf-16-le', 'utf-16be', 'utf-16-be'}
        )
        if decl not in allowed_decls:
            raise PresentationSceneError('pptx-unsupported-xml-encoding', f'{part_name}:{decl}', status_code=400)

    # Post-decode DTD / ENTITY / xml-stylesheet rejection (blocks UTF-16 / BOM DTD smuggling!)
    if _XML_FORBIDDEN_TEXT_RE.search(text):
        raise PresentationSceneError('pptx-unsafe-xml-doctype-or-entity', part_name, status_code=403)

    return text


def _parse_xml_bounded(
    raw: bytes,
    part_name: str,
    *,
    max_depth: int = MAX_XML_DEPTH,
    max_nodes: int = MAX_XML_NODES,
) -> ET.Element:
    """Decode and parse XML with strict post-decode XXE checks and depth/node budgets."""
    text = _decode_xml_strict(raw, part_name)
    depth = 0
    nodes = 0
    root: Optional[ET.Element] = None
    try:
        for event, elem in ET.iterparse(io.StringIO(text), events=('start', 'end')):
            if event == 'start':
                depth += 1
                nodes += 1
                if depth > max_depth:
                    raise PresentationSceneError('pptx-xml-depth-exceeded', part_name, status_code=400)
                if nodes > max_nodes:
                    raise PresentationSceneError('pptx-xml-node-budget-exceeded', part_name, status_code=400)
                if root is None:
                    root = elem
            else:
                depth -= 1
    except ET.ParseError as exc:
        raise PresentationSceneError('pptx-malformed-xml', f'{part_name}:{exc}', status_code=400) from exc

    if root is None:
        raise PresentationSceneError('pptx-empty-xml', part_name, status_code=400)
    return root


class _BoundedXmlArchiveReader:
    """Enforces per-member and cumulative XML/rels extraction budgets."""

    def __init__(
        self,
        zf: ZipFile,
        infos_by_name: Mapping[str, ZipInfo],
        *,
        max_member_bytes: int = MAX_XML_MEMBER_BYTES,
        max_total_bytes: int = MAX_TOTAL_XML_BYTES,
    ) -> None:
        self._zf = zf
        self._infos = infos_by_name
        self._max_member_bytes = max_member_bytes
        self._max_total_bytes = max_total_bytes
        self._total_read = 0

    def read_xml_root(self, member: str) -> ET.Element:
        info = self._infos.get(member)
        if info is None:
            raise PresentationSceneError('pptx-missing-part', member, status_code=400)
        if info.file_size > self._max_member_bytes:
            raise PresentationSceneError('pptx-xml-member-too-large', member, status_code=400)
        buf = bytearray()
        cap = self._max_member_bytes + 1
        try:
            with self._zf.open(info, 'r') as fp:
                while len(buf) < cap:
                    chunk = fp.read(min(65536, cap - len(buf)))
                    if not chunk:
                        break
                    buf.extend(chunk)
        except (BadZipFile, RuntimeError, zlib.error, EOFError, OSError) as exc:
            raise PresentationSceneError('pptx-corrupt-member', member, status_code=400) from exc

        actual_len = len(buf)
        if actual_len > self._max_member_bytes:
            raise PresentationSceneError('pptx-xml-member-too-large', member, status_code=400)
        if actual_len > RATIO_GUARD_MIN_BYTES:
            if info.compress_size <= 0 or (actual_len / float(info.compress_size)) > MAX_COMPRESSION_RATIO:
                raise PresentationSceneError('pptx-compression-ratio-bomb', member, status_code=400)

        self._total_read += actual_len
        if self._total_read > self._max_total_bytes:
            raise PresentationSceneError('pptx-xml-total-budget-exceeded', member, status_code=400)
        return _parse_xml_bounded(bytes(buf), member)


# ── XML Helpers ──────────────────────────────────────────────────────────────

def _local(tag: str) -> str:
    return tag.rsplit('}', 1)[-1] if '}' in tag else tag


def _attr_local(elem: ET.Element, local_name: str) -> Optional[str]:
    if local_name in elem.attrib:
        return elem.attrib[local_name]
    suffix = '}' + local_name
    for k, v in elem.attrib.items():
        if k.endswith(suffix):
            return v
    return None


def _rel_id_attr(elem: ET.Element) -> str:
    """Return the OOXML relationship `r:id` attribute (never colliding with plain `id="..."` on `p:sldId`)."""
    r_ns_key = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
    if r_ns_key in elem.attrib:
        return elem.attrib[r_ns_key].strip()
    for k, v in elem.attrib.items():
        if k.endswith('}id'):
            return v.strip()
    return ''


def _parse_int(val: Optional[str], default: int = 0) -> int:
    if val is None:
        return default
    s = str(val).strip()
    if not s:
        return default
    try:
        return int(s)
    except ValueError:
        return default


def _clamp_pct(val: float) -> float:
    return round(max(0.0, min(100.0, val)), 2)


def _emu_box_to_pct(
    x: float,
    y: float,
    cx: float,
    cy: float,
    sld_cx: int,
    sld_cy: int,
) -> Dict[str, float]:
    w_denom = float(max(1, sld_cx))
    h_denom = float(max(1, sld_cy))
    x_pct = _clamp_pct((x / w_denom) * 100.0)
    y_pct = _clamp_pct((y / h_denom) * 100.0)
    w_pct = _clamp_pct((max(0.0, cx) / w_denom) * 100.0)
    h_pct = _clamp_pct((max(0.0, cy) / h_denom) * 100.0)
    if x_pct + w_pct > 100.0:
        w_pct = round(max(0.0, 100.0 - x_pct), 2)
    if y_pct + h_pct > 100.0:
        h_pct = round(max(0.0, 100.0 - y_pct), 2)
    return {'x': x_pct, 'y': y_pct, 'w': w_pct, 'h': h_pct}


def _read_xfrm(elem: Optional[ET.Element]) -> Optional[Tuple[int, int, int, int]]:
    if elem is None:
        return None
    off = elem.find('{*}off')
    ext = elem.find('{*}ext')
    if off is None or ext is None:
        return None
    x = _parse_int(off.get('x'), 0)
    y = _parse_int(off.get('y'), 0)
    cx = _parse_int(ext.get('cx'), 0)
    cy = _parse_int(ext.get('cy'), 0)
    return x, y, cx, cy


def _read_grp_xfrm(elem: Optional[ET.Element]) -> Optional[Tuple[int, int, int, int, int, int, int, int]]:
    if elem is None:
        return None
    base = _read_xfrm(elem)
    if base is None:
        return None
    ch_off = elem.find('{*}chOff')
    ch_ext = elem.find('{*}chExt')
    if ch_off is None or ch_ext is None:
        return base + (base[0], base[1], max(1, base[2]), max(1, base[3]))
    ch_x = _parse_int(ch_off.get('x'), base[0])
    ch_y = _parse_int(ch_off.get('y'), base[1])
    ch_cx = max(1, _parse_int(ch_ext.get('cx'), base[2]))
    ch_cy = max(1, _parse_int(ch_ext.get('cy'), base[3]))
    return base + (ch_x, ch_y, ch_cx, ch_cy)


def _extract_shape_text(elem: ET.Element) -> str:
    lines: List[str] = []
    for p in elem.findall('.//{*}p'):
        txt = ''.join(t.text or '' for t in p.findall('.//{*}t')).strip()
        if txt:
            lines.append(txt)
    return ' '.join(lines).strip()


# ── Slide Shape Tree, Hotspots, Transitions, Timing & Feature Inspection ─────

def _collect_shapes_and_hotspots(
    sp_tree: ET.Element,
    *,
    sld_cx: int,
    sld_cy: int,
    slide_rels: Mapping[str, Tuple[str, str]],
    visible_page_by_path: Mapping[str, int],
    current_page: int,
    visible_count: int,
) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
    """Walk `p:spTree` recursively to map `spid -> geometry/label` and internal slide-jump hotspots."""
    shapes_by_id: Dict[str, Dict[str, Any]] = {}
    hotspots: List[Dict[str, Any]] = []
    seen_hotspot_keys: Set[Tuple[int, float, float, float, float]] = set()

    def _transform_box(
        box: Optional[Tuple[int, int, int, int]],
        group_stack: Sequence[Tuple[int, int, int, int, int, int, int, int]],
    ) -> Optional[Dict[str, float]]:
        if box is None:
            return None
        fx, fy, fcx, fcy = float(box[0]), float(box[1]), float(box[2]), float(box[3])
        for gx, gy, gcx, gcy, chx, chy, chcx, chcy in reversed(group_stack):
            sx = float(gcx) / float(max(1, chcx))
            sy = float(gcy) / float(max(1, chcy))
            fx = float(gx) + (fx - float(chx)) * sx
            fy = float(gy) + (fy - float(chy)) * sy
            fcx *= sx
            fcy *= sy
        if fcx <= 0 or fcy <= 0:
            return None
        return _emu_box_to_pct(fx, fy, fcx, fcy, sld_cx, sld_cy)

    def _resolve_hlink_target_page(hlink: ET.Element) -> Optional[int]:
        action = (hlink.get('action') or '').strip()
        if not action:
            return None
        low_action = action.lower()
        if low_action.startswith('ppaction://hlinksldjump'):
            rid = _rel_id_attr(hlink)
            rel_entry = slide_rels.get(rid)
            if rel_entry is None:
                return None
            target_path = rel_entry[1]
            page_num = visible_page_by_path.get(target_path)
            if page_num is not None and 1 <= page_num <= visible_count:
                return page_num
            return None
        if low_action.startswith('ppaction://hlinkshowjump'):
            if 'jump=nextslide' in low_action and current_page < visible_count:
                return current_page + 1
            if 'jump=previousslide' in low_action and current_page > 1:
                return current_page - 1
            if 'jump=firstslide' in low_action and visible_count >= 1:
                return 1
            if 'jump=lastslide' in low_action and visible_count >= 1:
                return visible_count
        return None

    def _walk(
        container: ET.Element,
        group_stack: List[Tuple[int, int, int, int, int, int, int, int]],
    ) -> None:
        for child in container:
            tag = _local(child.tag)
            if tag == 'grpSp':
                nv_grp = child.find('{*}nvGrpSpPr/{*}cNvPr')
                grp_xfrm_el = child.find('{*}grpSpPr/{*}xfrm')
                grp_t = _read_grp_xfrm(grp_xfrm_el)
                if nv_grp is not None:
                    spid = (nv_grp.get('id') or '').strip()
                    name = (nv_grp.get('name') or '').strip()
                    if spid and grp_t is not None:
                        box_pct = _transform_box(grp_t[:4], group_stack)
                        if box_pct is not None:
                            shapes_by_id[spid] = {
                                'spid': spid,
                                'label': (name or f'Group {spid}')[:MAX_LABEL_CHARS],
                                'box_pct': box_pct,
                            }
                if grp_t is not None:
                    group_stack.append(grp_t)
                    _walk(child, group_stack)
                    group_stack.pop()
                else:
                    _walk(child, group_stack)
                continue

            if tag not in ('sp', 'pic', 'graphicFrame', 'cxnSp'):
                continue

            nv_pr_map = {
                'sp': '{*}nvSpPr/{*}cNvPr',
                'pic': '{*}nvPicPr/{*}cNvPr',
                'graphicFrame': '{*}nvGraphicFramePr/{*}cNvPr',
                'cxnSp': '{*}nvCxnSpPr/{*}cNvPr',
            }
            c_nv_pr = child.find(nv_pr_map[tag])
            spid = (c_nv_pr.get('id') or '').strip() if c_nv_pr is not None else ''
            name = (c_nv_pr.get('name') or '').strip() if c_nv_pr is not None else ''

            if tag == 'graphicFrame':
                xfrm_el = child.find('{*}xfrm')
            else:
                xfrm_el = child.find('{*}spPr/{*}xfrm')
            raw_box = _read_xfrm(xfrm_el)
            box_pct = _transform_box(raw_box, group_stack)
            text_label = _extract_shape_text(child)
            label = (text_label or name or (f'Shape {spid}' if spid else 'Element'))[:MAX_LABEL_CHARS]

            if spid:
                shapes_by_id[spid] = {
                    'spid': spid,
                    'label': label,
                    'box_pct': box_pct,
                }

            # Scan for internal slide-jump hyperlinks on shape or text runs
            if box_pct is not None and len(hotspots) < MAX_HOTSPOTS_PER_SLIDE:
                for hlink in child.findall('.//{*}hlinkClick'):
                    target_page = _resolve_hlink_target_page(hlink)
                    if target_page is None:
                        continue
                    hkey = (target_page, box_pct['x'], box_pct['y'], box_pct['w'], box_pct['h'])
                    if hkey in seen_hotspot_keys:
                        continue
                    seen_hotspot_keys.add(hkey)
                    hotspots.append({
                        'kind': 'slide_jump',
                        'target_page': target_page,
                        'box_pct': box_pct,
                        'label': label,
                    })
                    if len(hotspots) >= MAX_HOTSPOTS_PER_SLIDE:
                        break

    _walk(sp_tree, [])
    return shapes_by_id, hotspots


def _parse_transition_element(trans_el: ET.Element) -> Dict[str, Any]:
    kind = 'none'
    direction = ''
    for child in trans_el:
        cname = _local(child.tag).lower()
        if cname in _TRANSITION_KIND_MAP:
            kind = _TRANSITION_KIND_MAP[cname]
            raw_dir = (child.get('dir') or child.get('orient') or '').strip().lower()
            direction = _DIRECTION_MAP.get(raw_dir, '')
            break
    if kind == 'none' and (trans_el.attrib or list(trans_el)):
        kind = 'fade'

    dur_raw = _attr_local(trans_el, 'dur')
    if dur_raw is not None:
        duration_ms = max(100, min(5000, _parse_int(dur_raw, 600)))
    else:
        spd = (trans_el.get('spd') or '').strip().lower()
        if spd in _SPEED_MS_MAP:
            duration_ms = _SPEED_MS_MAP[spd]
        elif kind == 'none':
            duration_ms = 0
        elif kind == 'cut':
            duration_ms = 120
        else:
            duration_ms = 550

    return {
        'kind': kind,
        'duration_ms': duration_ms,
        'direction': direction,
    }


def _extract_transition(slide_root: ET.Element) -> Dict[str, Any]:
    # Check mc:AlternateContent Choice first (captures p159:morph!) before Fallback / direct p:transition
    for child in slide_root:
        tag = _local(child.tag)
        if tag == 'AlternateContent':
            choice_trans: Optional[ET.Element] = None
            fallback_trans: Optional[ET.Element] = None
            for ac_child in child:
                ac_tag = _local(ac_child.tag)
                if ac_tag == 'Choice':
                    t = ac_child.find('{*}transition')
                    if t is not None and choice_trans is None:
                        choice_trans = t
                elif ac_tag == 'Fallback':
                    t = ac_child.find('{*}transition')
                    if t is not None and fallback_trans is None:
                        fallback_trans = t
            if choice_trans is not None:
                parsed = _parse_transition_element(choice_trans)
                if parsed['kind'] != 'none':
                    return parsed
            if fallback_trans is not None:
                return _parse_transition_element(fallback_trans)
        elif tag == 'transition':
            return _parse_transition_element(child)

    return {'kind': 'none', 'duration_ms': 0, 'direction': ''}


def _map_animation_effect_kind(preset_class: str, preset_id: int) -> str:
    if preset_class == 'entrance':
        return _ENTRANCE_PRESET_MAP.get(preset_id, 'fade')
    if preset_class == 'emphasis':
        return _EMPHASIS_PRESET_MAP.get(preset_id, 'pulse')
    if preset_class == 'exit':
        return _EXIT_PRESET_MAP.get(preset_id, 'fade_out')
    return 'motion_path'


def _extract_delay_ms(ctn: ET.Element) -> int:
    st_lst = ctn.find('{*}stCondLst')
    if st_lst is None:
        return 0
    for cond in st_lst.findall('{*}cond'):
        d = cond.get('delay')
        if d is not None and d != 'indefinite':
            val = _parse_int(d, 0)
            if val > 0:
                return min(10_000, val)
    return 0


def _extract_timing_steps(
    slide_root: ET.Element,
    shapes_by_id: Mapping[str, Mapping[str, Any]],
    unsupported: Set[str],
) -> List[Dict[str, Any]]:
    timing = slide_root.find('{*}timing')
    if timing is None:
        return []

    if timing.find('.//{*}animMotion') is not None:
        unsupported.add('custom_motion_path')
    if timing.find('.//{*}bldDgm') is not None:
        unsupported.add('smartart_animation')

    steps: List[Dict[str, Any]] = []
    total_effects = 0

    def _append_effect(trigger: str, effect: Dict[str, Any]) -> None:
        nonlocal total_effects
        if total_effects >= MAX_EFFECTS_PER_SLIDE:
            return
        if trigger == 'on_click' or not steps:
            if len(steps) >= MAX_STEPS_PER_SLIDE:
                return
            steps.append({
                'step_index': len(steps) + 1,
                'trigger': 'on_click' if trigger == 'on_click' or not steps else trigger,
                'effects': [effect],
            })
            total_effects += 1
        else:
            steps[-1]['effects'].append(effect)
            total_effects += 1

    # Walk all cTn elements in document order looking for effect nodes
    _PRESET_CLASS_NORM = {
        'entr': 'entrance',
        'emph': 'emphasis',
        'exit': 'exit',
        'path': 'path',
    }
    _NODE_TYPE_TRIGGER = {
        'clickeffect': 'on_click',
        'witheffect': 'with_previous',
        'aftereffect': 'after_previous',
    }

    for ctn in timing.iter():
        if _local(ctn.tag) != 'cTn':
            continue
        node_type = (ctn.get('nodeType') or '').strip().lower()
        if node_type not in _NODE_TYPE_TRIGGER:
            continue
        trigger = _NODE_TYPE_TRIGGER[node_type]

        raw_pclass = (ctn.get('presetClass') or '').strip().lower()
        preset_class = _PRESET_CLASS_NORM.get(raw_pclass)
        if preset_class is None:
            # Infer class from child behaviors if presetClass omitted
            if ctn.find('.//{*}animMotion') is not None:
                preset_class = 'path'
            else:
                preset_class = 'entrance'
        if preset_class == 'path':
            unsupported.add('custom_motion_path')

        preset_id = _parse_int(ctn.get('presetID'), 10)
        preset_subtype = _parse_int(ctn.get('presetSubtype'), 0)

        # Duration may sit on this cTn or on a direct child behavior's cBhvr/cTn
        dur_str = ctn.get('dur')
        dur_ms = 500
        if dur_str and dur_str != 'indefinite':
            dur_ms = max(80, min(10_000, _parse_int(dur_str, 500)))
        else:
            for sub_ctn in ctn.findall('.//{*}cBhvr/{*}cTn'):
                sd = sub_ctn.get('dur')
                if sd and sd != 'indefinite':
                    dur_ms = max(80, min(10_000, _parse_int(sd, 500)))
                    break

        delay_ms = _extract_delay_ms(ctn)
        # Find target shape ID(s) inside this effect node
        spids: List[str] = []
        for sp_tgt in ctn.findall('.//{*}spTgt'):
            sid = (sp_tgt.get('spid') or '').strip()
            if sid and sid not in spids:
                spids.append(sid)
        if not spids:
            continue

        kind = _map_animation_effect_kind(preset_class, preset_id)
        for idx, sid in enumerate(spids):
            shape_info = shapes_by_id.get(sid)
            eff_trigger = trigger if idx == 0 else 'with_previous'
            effect = {
                'spid': sid,
                'label': str(shape_info['label']) if shape_info else f'Shape {sid}',
                'preset_class': preset_class,
                'kind': kind,
                'preset_id': preset_id,
                'preset_subtype': preset_subtype,
                'duration_ms': dur_ms,
                'delay_ms': delay_ms,
                'trigger': eff_trigger,
                'box_pct': dict(shape_info['box_pct']) if (shape_info and shape_info.get('box_pct')) else None,
            }
            _append_effect(eff_trigger, effect)
            if total_effects >= MAX_EFFECTS_PER_SLIDE:
                break
        if total_effects >= MAX_EFFECTS_PER_SLIDE:
            break

    return steps


def _detect_slide_unsupported_features(
    slide_root: ET.Element,
    slide_rels: Mapping[str, Tuple[str, str]],
    package_unsupported: Set[str],
) -> Set[str]:
    feats: Set[str] = set()
    has_diagram = False
    has_timing = slide_root.find('{*}timing') is not None

    for elem in slide_root.iter():
        ltag = _local(elem.tag).lower()
        if ltag == 'model3d':
            feats.add('3d_model')
        elif ltag in ('videofile', 'video'):
            feats.add('embedded_video')
        elif ltag in ('audiofile', 'audio'):
            feats.add('embedded_audio')
        elif ltag == 'animmotion':
            feats.add('custom_motion_path')
        elif ltag == 'oleobj':
            feats.add('ole_object')
        elif ltag == 'blddgm':
            feats.add('smartart_animation')
        elif ltag == 'relids' and 'diagram' in elem.tag.lower():
            has_diagram = True

    for rel_type, target_path in slide_rels.values():
        low_type = rel_type.lower()
        low_target = target_path.lower()
        if 'video' in low_type or low_target.endswith(_VIDEO_EXTS):
            feats.add('embedded_video')
        elif 'audio' in low_type or low_target.endswith(_AUDIO_EXTS):
            feats.add('embedded_audio')
        elif 'oleobject' in low_type or '/embeddings/' in low_target:
            feats.add('ole_object')
        elif 'diagram' in low_type or '/diagrams/' in low_target:
            has_diagram = True
        elif 'model3d' in low_type or low_target.endswith(_MODEL3D_EXTS):
            feats.add('3d_model')

    if has_diagram and has_timing:
        feats.add('smartart_animation')

    # Package-level features such as vba_macro / 3d_model affect the deck
    feats.update(package_unsupported)
    return feats


def _extract_slide_title(slide_root: ET.Element, page: int) -> str:
    title_candidates: List[str] = []
    body_lines: List[str] = []
    for sp in slide_root.findall('.//{*}sp'):
        ph = sp.find('.//{*}nvSpPr/{*}nvPr/{*}ph')
        ph_type = (ph.get('type') or '').strip().lower() if ph is not None else ''
        if ph_type in _DECORATIVE_PH_TYPES:
            continue
        lines = [
            ''.join(t.text or '' for t in p.findall('.//{*}t')).strip()
            for p in sp.findall('.//{*}p')
        ]
        lines = [ln for ln in lines if ln]
        if not lines:
            continue
        if ph_type in _TITLE_PH_TYPES:
            title_candidates.extend(lines)
        body_lines.extend(lines)

    for cand in title_candidates:
        if cand:
            return cand[:MAX_TITLE_CHARS]
    for cand in body_lines:
        if cand and not _NUMERIC_ONLY_RE.fullmatch(cand):
            return cand[:MAX_TITLE_CHARS]
    return f'Slide {page}'


def _parse_rels_map(
    reader: _BoundedXmlArchiveReader,
    rels_part: str,
    base_part: str,
    infos_by_name: Mapping[str, ZipInfo],
    *,
    rels_root_cache: Optional[Dict[str, ET.Element]] = None,
) -> Dict[str, Tuple[str, str]]:
    """Parse a `.rels` file fail-closed: REJECT any `TargetMode="External"`."""
    if rels_part not in infos_by_name:
        return {}
    if rels_root_cache is not None and rels_part in rels_root_cache:
        root = rels_root_cache[rels_part]
    else:
        root = reader.read_xml_root(rels_part)
        if rels_root_cache is not None:
            rels_root_cache[rels_part] = root
    out: Dict[str, Tuple[str, str]] = {}
    for rel in root:
        if _local(rel.tag) != 'Relationship':
            continue
        tmode = (rel.get('TargetMode') or 'Internal').strip()
        if tmode.lower() != 'internal':
            raise PresentationSceneError(
                'pptx-external-relationship-rejected',
                f'{rels_part}:{rel.get("Id") or ""}',
                status_code=403,
            )
        rid = (rel.get('Id') or '').strip()
        rtype = (rel.get('Type') or '').strip()
        raw_target = (rel.get('Target') or '').strip()
        if not rid or not raw_target:
            continue
        norm_target = _resolve_rel_target(base_part, raw_target)
        out[rid] = (rtype, norm_target)
    return out


def _validate_all_archive_rels(
    reader: _BoundedXmlArchiveReader,
    infos_by_name: Mapping[str, ZipInfo],
) -> Dict[str, ET.Element]:
    """Parse EVERY `.rels` member in the archive within the XML budget and reject any external relationship.

    Post-XML parsing decodes character references (e.g. `&#69;xternal`) before inspection and covers
    hidden slides, layouts, notes, and package-level relationships alike.
    """
    cache: Dict[str, ET.Element] = {}
    for member in sorted(infos_by_name.keys()):
        if not member.lower().endswith('.rels'):
            continue
        root = reader.read_xml_root(member)
        for rel in root:
            if _local(rel.tag) != 'Relationship':
                continue
            tmode = (rel.get('TargetMode') or 'Internal').strip()
            if tmode.lower() != 'internal':
                raise PresentationSceneError(
                    'pptx-external-relationship-rejected',
                    f'{member}:{rel.get("Id") or ""}',
                    status_code=403,
                )
        cache[member] = root
    return cache


def _extract_notes_text(
    reader: _BoundedXmlArchiveReader,
    slide_rels: Mapping[str, Tuple[str, str]],
    infos_by_name: Mapping[str, ZipInfo],
) -> str:
    for rtype, target_path in slide_rels.values():
        if 'notesslide' not in rtype.lower() and not target_path.startswith('ppt/notesSlides/'):
            continue
        if target_path not in infos_by_name:
            continue
        n_root = reader.read_xml_root(target_path)
        n_lines: List[str] = []
        for nsp in n_root.findall('.//{*}sp'):
            nph = nsp.find('.//{*}nvSpPr/{*}nvPr/{*}ph')
            nph_type = (nph.get('type') or '').strip().lower() if nph is not None else ''
            if nph_type in _DECORATIVE_PH_TYPES:
                continue
            for np in nsp.findall('.//{*}p'):
                ntxt = ''.join(t.text or '' for t in np.findall('.//{*}t')).strip()
                if ntxt and not _NUMERIC_ONLY_RE.fullmatch(ntxt):
                    n_lines.append(ntxt)
        return '\n'.join(n_lines)[:MAX_NOTES_CHARS]
    return ''


# ── Master Entry Point ───────────────────────────────────────────────────────

def extract_presentation_scene(
    data: bytes,
    *,
    max_pages: int = 100,
    public_projection: bool = False,
) -> Dict[str, Any]:
    """Extract a hardened, interactive presentation scene from raw PPTX bytes."""
    if not isinstance(data, (bytes, bytearray)):
        raise PresentationSceneError('pptx-invalid-bytes', status_code=400)
    raw = bytes(data)
    safe_max_pages = max(1, min(int(max_pages), 5000))

    # 1. Pre-ZipFile raw EOCD / ZIP64 central directory guard (P1-05)
    validate_zip_eocd_pre_parse(raw)

    try:
        zf = ZipFile(io.BytesIO(raw), 'r')
    except (BadZipFile, OSError, ValueError) as exc:
        raise PresentationSceneError('pptx-corrupt-zip', status_code=400) from exc

    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_MEMBERS:
            raise PresentationSceneError('pptx-zip-member-limit-exceeded', status_code=400)

        infos_by_name: Dict[str, ZipInfo] = {}
        package_unsupported: Set[str] = set()
        for info in infos:
            if info.flag_bits & 1:
                raise PresentationSceneError('pptx-encrypted-archive-rejected', status_code=403)
            if (info.external_attr >> 28) == 10:
                raise PresentationSceneError('pptx-symlink-member-rejected', status_code=400)
            name = _normalize_zip_member_name(info.filename)
            if name in infos_by_name:
                raise PresentationSceneError('pptx-duplicate-zip-member', name, status_code=400)
            infos_by_name[name] = info

            low = name.lower()
            if 'vbaproject' in low or low.endswith('.vba'):
                package_unsupported.add('vba_macro')
            elif low.endswith(_MODEL3D_EXTS):
                package_unsupported.add('3d_model')

        if 'ppt/presentation.xml' not in infos_by_name:
            raise PresentationSceneError('pptx-missing-presentation-xml', status_code=400)

        reader = _BoundedXmlArchiveReader(zf, infos_by_name)
        # Validate EVERY `.rels` member in the archive before projecting any slides (covers hidden slides & entity obfuscation)
        rels_root_cache = _validate_all_archive_rels(reader, infos_by_name)
        pres_root = reader.read_xml_root('ppt/presentation.xml')
        pres_rels = _parse_rels_map(
            reader,
            'ppt/_rels/presentation.xml.rels',
            'ppt/presentation.xml',
            infos_by_name,
            rels_root_cache=rels_root_cache,
        )

        # Slide dimensions (`p:sldSz`)
        sld_sz = pres_root.find('{*}sldSz')
        sld_cx = _parse_int(sld_sz.get('cx') if sld_sz is not None else None, DEFAULT_SLIDE_CX)
        sld_cy = _parse_int(sld_sz.get('cy') if sld_sz is not None else None, DEFAULT_SLIDE_CY)
        if sld_cx <= 0 or sld_cy <= 0:
            sld_cx, sld_cy = DEFAULT_SLIDE_CX, DEFAULT_SLIDE_CY
        aspect_ratio = round(float(sld_cx) / float(sld_cy), 4)

        # Authoritative slide order strictly via `p:sldIdLst` (NEVER filename numbering!)
        ordered_paths: List[str] = []
        sld_id_lst = pres_root.find('{*}sldIdLst')
        if sld_id_lst is not None:
            for sld_id_el in sld_id_lst.findall('{*}sldId'):
                rid = _rel_id_attr(sld_id_el)
                rel_entry = pres_rels.get(rid)
                if rel_entry is None:
                    continue
                target_path = rel_entry[1]
                if target_path in infos_by_name:
                    ordered_paths.append(target_path)

        # Pass 1: Load slides in `p:sldIdLst` order, separate visible vs hidden (`show="0"`),
        # and build authoritative `slide_path -> visible_page` map clamped to `safe_max_pages`.
        visible_records: List[Tuple[int, str, ET.Element]] = []
        visible_page_by_path: Dict[str, int] = {}
        total_visible = 0
        hidden_count = 0

        for s_path in ordered_paths:
            s_root = reader.read_xml_root(s_path)
            show_attr = (s_root.get('show') or '1').strip().lower()
            if show_attr in ('0', 'false'):
                hidden_count += 1
                continue
            total_visible += 1
            if total_visible <= safe_max_pages:
                visible_page_by_path[s_path] = total_visible
                visible_records.append((total_visible, s_path, s_root))

        visible_count = len(visible_records)
        truncated = total_visible > safe_max_pages

        # Pass 2: Extract transitions, click-stepped timing, internal hotspots, notes & unsupported features
        slides_out: List[Dict[str, Any]] = []
        all_unsupported: Set[str] = set(package_unsupported)

        for page_num, s_path, s_root in visible_records:
            s_dir = posixpath.dirname(s_path)
            s_base = posixpath.basename(s_path)
            s_rels_path = f'{s_dir}/_rels/{s_base}.rels' if s_dir else f'_rels/{s_base}.rels'
            s_rels = _parse_rels_map(reader, s_rels_path, s_path, infos_by_name, rels_root_cache=rels_root_cache)

            title = _extract_slide_title(s_root, page_num)
            notes = '' if public_projection else _extract_notes_text(reader, s_rels, infos_by_name)
            transition = _extract_transition(s_root)

            sp_tree = s_root.find('{*}cSld/{*}spTree')
            if sp_tree is not None:
                shapes_by_id, hotspots = _collect_shapes_and_hotspots(
                    sp_tree,
                    sld_cx=sld_cx,
                    sld_cy=sld_cy,
                    slide_rels=s_rels,
                    visible_page_by_path=visible_page_by_path,
                    current_page=page_num,
                    visible_count=visible_count,
                )
            else:
                shapes_by_id, hotspots = {}, []

            slide_unsupported = _detect_slide_unsupported_features(s_root, s_rels, package_unsupported)
            steps = _extract_timing_steps(s_root, shapes_by_id, slide_unsupported)
            all_unsupported.update(slide_unsupported)

            slides_out.append({
                'page': page_num,
                'title': title,
                'notes': notes,
                'transition': transition,
                'steps': steps,
                'hotspots': hotspots,
                'unsupported_features': sorted(slide_unsupported),
            })

    scene: Dict[str, Any] = {
        'schema_version': CURRENT_SCENE_SCHEMA_VERSION,
        'slide_width_emu': sld_cx,
        'slide_height_emu': sld_cy,
        'aspect_ratio': aspect_ratio,
        'slide_count': visible_count,
        'total_visible_slides': total_visible,
        'truncated': truncated,
        'public_projection': bool(public_projection),
        'unsupported_features': sorted(all_unsupported),
        'slides': slides_out,
    }
    if not public_projection:
        scene['hidden_slide_count'] = hidden_count
    return scene


def extract_visible_slide_projection_map(
    data: bytes,
    *,
    max_pages: int = 100,
) -> Dict[str, Any]:
    """Return authoritative visible-slide mapping (`p:sldIdLst` 1-based original indices -> visible pages & titles).

    Used by `PreviewShareService` to ensure shared `outline` and `pages/<n>` align strictly with
    `presentation-scene`'s public projection (omitting hidden slides `show="0"` and stripping notes).
    """
    if not isinstance(data, (bytes, bytearray)):
        raise PresentationSceneError('pptx-invalid-bytes', status_code=400)
    raw = bytes(data)
    safe_max_pages = max(1, min(int(max_pages), 5000))
    validate_zip_eocd_pre_parse(raw)
    try:
        zf = ZipFile(io.BytesIO(raw), 'r')
    except (BadZipFile, OSError, ValueError) as exc:
        raise PresentationSceneError('pptx-corrupt-zip', status_code=400) from exc

    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_MEMBERS:
            raise PresentationSceneError('pptx-zip-member-limit-exceeded', status_code=400)
        infos_by_name: Dict[str, ZipInfo] = {}
        for info in infos:
            if info.flag_bits & 1:
                raise PresentationSceneError('pptx-encrypted-archive-rejected', status_code=403)
            if (info.external_attr >> 28) == 10:
                raise PresentationSceneError('pptx-symlink-member-rejected', status_code=400)
            name = _normalize_zip_member_name(info.filename)
            if name in infos_by_name:
                raise PresentationSceneError('pptx-duplicate-zip-member', name, status_code=400)
            infos_by_name[name] = info
        if 'ppt/presentation.xml' not in infos_by_name:
            raise PresentationSceneError('pptx-missing-presentation-xml', status_code=400)

        reader = _BoundedXmlArchiveReader(zf, infos_by_name)
        rels_root_cache = _validate_all_archive_rels(reader, infos_by_name)
        pres_root = reader.read_xml_root('ppt/presentation.xml')
        pres_rels = _parse_rels_map(
            reader,
            'ppt/_rels/presentation.xml.rels',
            'ppt/presentation.xml',
            infos_by_name,
            rels_root_cache=rels_root_cache,
        )

        ordered_paths: List[str] = []
        sld_id_lst = pres_root.find('{*}sldIdLst')
        if sld_id_lst is not None:
            for sld_id_el in sld_id_lst.findall('{*}sldId'):
                rid = _rel_id_attr(sld_id_el)
                rel_entry = pres_rels.get(rid)
                if rel_entry is not None and rel_entry[1] in infos_by_name:
                    ordered_paths.append(rel_entry[1])

        visible_orig_indices: List[int] = []
        hidden_orig_indices: List[int] = []
        outline: List[Dict[str, Any]] = []
        total_slides = len(ordered_paths)
        visible_page = 0
        for orig_idx, s_path in enumerate(ordered_paths, start=1):
            s_root = reader.read_xml_root(s_path)
            show_attr = (s_root.get('show') or '1').strip().lower()
            if show_attr in ('0', 'false'):
                hidden_orig_indices.append(orig_idx)
                continue
            visible_page += 1
            if visible_page <= safe_max_pages:
                visible_orig_indices.append(orig_idx)
                outline.append({
                    'title': _extract_slide_title(s_root, visible_page)[:120],
                    'level': 1,
                    'page': visible_page,
                })

    return {
        'total_slides': total_slides,
        'visible_orig_indices': visible_orig_indices,
        'hidden_orig_indices': hidden_orig_indices,
        'visible_count': len(visible_orig_indices),
        'outline': outline,
    }
