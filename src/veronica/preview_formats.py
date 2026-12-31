"""Format detection, executable safety budgets, and pure-stdlib untrusted document parsers.

Zero external dependencies (Python 3.14+ stdlib only).

Security invariants:
  - File extensions and declared MIME types are treated strictly as hints; true format is
    determined via magic bytes, container inspection, UTF-8 validation, and allowlisted parsers.
  - Conflicting, encrypted, polyglot, bomb-like, or malformed inputs fail closed.
  - Executable numerical budgets cap ZIP member count, uncompressed size, compression ratio,
    nesting depth, XML DTD/XXE/external links, macros/VBA/ActiveX, image pixels/frames,
    spreadsheet rows/columns, and page counts.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
import hashlib
import io
import json
from pathlib import PurePosixPath
import posixpath
import re
import struct
import time
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
import zlib

from veronica.adapters.artifact_scan_boundary import (
    DENY as SCAN_DENY_RE,
    PRIVATE as SCAN_PRIVATE_RE,
    _odf_has_forbidden_path,
    inspect_content,
    valid_image,
)
from veronica.governed_registries import (
    FormatRuleDescriptor,
    FormatRuleRegistry,
    build_default_format_rule_registry,
)
from veronica.preview_contract import (
    DEFAULT_EDIT_MODE_BY_FORMAT,
    DEFAULT_ISOLATION_TIER_BY_FORMAT,
    DEFAULT_TRANSPORT_BY_FORMAT,
    HARD_MAX_PAGES,
    HARD_MAX_SHEET_COLS,
    HARD_MAX_SHEET_ROWS,
    HARD_MAX_SHEETS,
)
from veronica.safe_archive import (
    ArchiveLimits,
    SafeArchiveError,
    SafeXmlError,
    SafeZipArchive,
    decode_xml_bytes_strict,
    parse_xml_strict,
)

# ── Executable Safety Budgets ────────────────────────────────────────────────

@dataclass(frozen=True)
class ArchiveInspectionBudget:
    """Single authoritative archive budget shared by detection, scanning, and patching."""

    max_members: int = 2048
    max_xml_uncompressed_bytes: int = 48 * 1024 * 1024     # 48 MiB strict XML/rels budget
    max_media_uncompressed_bytes: int = 256 * 1024 * 1024  # 256 MiB read-only media budget
    max_edit_uncompressed_bytes: int = 64 * 1024 * 1024    # 64 MiB editing/patching budget
    max_compression_ratio: float = 100.0
    max_member_read_bytes: int = 48 * 1024 * 1024
    max_timeout_seconds: float = 10.0


DEFAULT_ARCHIVE_BUDGET = ArchiveInspectionBudget()

MAX_ZIP_MEMBERS = DEFAULT_ARCHIVE_BUDGET.max_members
MAX_ZIP_UNCOMPRESSED_BYTES = DEFAULT_ARCHIVE_BUDGET.max_xml_uncompressed_bytes
MAX_ZIP_COMPRESSION_RATIO = DEFAULT_ARCHIVE_BUDGET.max_compression_ratio
MAX_IMAGE_PIXELS = 12_000_000
MAX_IMAGE_DIMENSION = 16_384
MAX_GIF_FRAMES = 300
MAX_JSON_DEPTH = 32
MAX_CSV_ROWS_PAGE = 500
MAX_CSV_FIELD_BYTES = 128 * 1024
MAX_CSV_RECORD_BYTES = 512 * 1024
_CSV_FAST_SKIP_SPECIAL_RE = re.compile(rb'["\r\n]')
MAX_OFFICE_OUTLINE_ITEMS = 200
MAX_OFFICE_TEXT_BYTES = 2 * 1024 * 1024

_DANGEROUS_YAML_TAG_RE = re.compile(r'!!(?:python|ruby|perl|java|js|php|exec|map:)|!<tag:yaml\.org,2002:python', re.I)
_XML_UNSAFE_RE = re.compile(rb'<!(?:DOCTYPE|ENTITY)|<\?xml-stylesheet', re.I)
_HTML_DTD_UNSAFE_RE = re.compile(rb'<!ENTITY|<!DOCTYPE\s+[^>]*(?:SYSTEM|PUBLIC|\[)|<\?xml-stylesheet', re.I)
_PDF_ACTIVE_RE = re.compile(
    rb'/(?:JavaScript|JS|Launch|OpenAction|AA|EmbeddedFile|Encrypt|RichMedia|URI|SubmitForm|ImportData)\b'
)
_PLAYLIST_OR_EXT_MEDIA_RE = re.compile(
    rb'^\s*(?:#EXTM3U|\[playlist\]|<asx\b|<smil\b|https?://|rtsp://|file://)', re.I
)
_EXECUTABLE_MAGICS: Tuple[bytes, ...] = (
    b'\x7fELF',       # Linux ELF
    b'MZ',            # Windows PE
    b'\xfe\xed\xfa\xce',
    b'\xfe\xed\xfa\xcf',
    b'\xcf\xfa\xed\xfe',
    b'\xca\xfe\xba\xbe',  # Mach-O / Java class
    b'\x00asm',       # WebAssembly
)

_CODE_EXTS = frozenset((
    'py', 'pyi', 'ts', 'tsx', 'mts', 'cts', 'js', 'jsx', 'mjs', 'cjs', 'css', 'scss', 'less',
    'go', 'rs', 'java', 'kt', 'kts', 'c', 'h', 'cpp', 'cc', 'cxx', 'hpp', 'cs', 'rb', 'php',
    'swift', 'lua', 'r', 'sh', 'bash', 'zsh', 'fish', 'sql', 'toml', 'ini', 'cfg', 'conf',
    'env', 'xml', 'graphql', 'gql', 'proto', 'dockerfile', 'makefile', 'ps1', 'bat', 'cmd',
))
_TEXT_EXTS = frozenset(('txt', 'log', 'rst', 'tex', 'gitignore', 'dockerignore', 'editorconfig'))
_MARKDOWN_EXTS = frozenset(('md', 'markdown', 'mdx'))
_HTML_EXTS = frozenset(('html', 'htm'))
_JSON_EXTS = frozenset(('json', 'jsonl', 'jsonc'))
_YAML_EXTS = frozenset(('yaml', 'yml'))
_IMAGE_EXTS = frozenset(('png', 'jpg', 'jpeg', 'webp', 'gif', 'bmp', 'ico'))
_VIDEO_EXTS = frozenset(('mp4', 'webm', 'mov', 'm4v', 'ogv'))
_AUDIO_EXTS = frozenset(('mp3', 'wav', 'ogg', 'flac', 'm4a', 'aac', 'opus'))

MIME_BY_FORMAT: Mapping[str, str] = {
    'code': 'text/plain; charset=utf-8',
    'text': 'text/plain; charset=utf-8',
    'markdown': 'text/markdown; charset=utf-8',
    'html': 'text/html; charset=utf-8',
    'svg': 'image/svg+xml',
    'json': 'application/json; charset=utf-8',
    'yaml': 'application/yaml; charset=utf-8',
    'csv': 'text/csv; charset=utf-8',
    'tsv': 'text/tab-separated-values; charset=utf-8',
    'image': 'image/png',
    'pdf': 'application/pdf',
    'video': 'video/mp4',
    'audio': 'audio/mpeg',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'odt': 'application/vnd.oasis.opendocument.text',
    'odp': 'application/vnd.oasis.opendocument.presentation',
    'ods': 'application/vnd.oasis.opendocument.spreadsheet',
    'binary': 'application/octet-stream',
}


@dataclass(frozen=True)
class FormatDetectionResult:
    format: str
    mime_type: str
    is_text: bool
    safe_for_preview: bool
    safety_reason: str = 'ok'
    conflict_detected: bool = False
    media_metadata: Dict[str, Any] = field(default_factory=dict)


def _ext_of(filename: str) -> str:
    base = PurePosixPath(filename or '').name.lower()
    if base in ('dockerfile', 'makefile', 'gnumakefile'):
        return base
    if '.' not in base or base.startswith('.') and base.count('.') == 1:
        return ''
    return base.rsplit('.', 1)[1]


# ── Bounded Image Dimension & Bomb Parsers ───────────────────────────────────

def inspect_image_header(data: bytes) -> Tuple[Optional[str], Dict[str, Any], Optional[str]]:
    """Inspect PNG/JPEG/GIF/WebP/BMP/ICO magic & pixel/frame budgets without third-party decoders."""
    if len(data) < 8:
        return None, {}, None

    # PNG
    if data.startswith(b'\x89PNG\r\n\x1a\n') and len(data) >= 24:
        if data[12:16] != b'IHDR':
            return 'image/png', {}, 'malformed-png-ihdr'
        w, h = struct.unpack('>II', data[16:24])
        if w <= 0 or h <= 0 or w > MAX_IMAGE_DIMENSION or h > MAX_IMAGE_DIMENSION or w * h > MAX_IMAGE_PIXELS:
            return 'image/png', {'width': w, 'height': h}, 'image-pixel-budget-exceeded'
        return 'image/png', {'width': w, 'height': h, 'codec': 'png'}, None

    # JPEG
    if data.startswith(b'\xff\xd8\xff'):
        pos = 2
        n = len(data)
        while pos + 4 <= n:
            if data[pos] != 0xFF:
                break
            marker = data[pos + 1]
            pos += 2
            if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                continue
            if pos + 2 > n:
                break
            seg_len = struct.unpack('>H', data[pos:pos + 2])[0]
            if seg_len < 2 or pos + seg_len > n:
                return 'image/jpeg', {}, 'malformed-jpeg-segment'
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                if seg_len < 7:
                    return 'image/jpeg', {}, 'malformed-jpeg-sof'
                h, w = struct.unpack('>HH', data[pos + 3:pos + 7])
                if w <= 0 or h <= 0 or w > MAX_IMAGE_DIMENSION or h > MAX_IMAGE_DIMENSION or w * h > MAX_IMAGE_PIXELS:
                    return 'image/jpeg', {'width': w, 'height': h}, 'image-pixel-budget-exceeded'
                return 'image/jpeg', {'width': w, 'height': h, 'codec': 'jpeg'}, None
            pos += seg_len
        return 'image/jpeg', {}, 'malformed-jpeg-no-sof'

    # GIF
    if data[:6] in (b'GIF87a', b'GIF89a') and len(data) >= 10:
        w, h = struct.unpack('<HH', data[6:10])
        if w <= 0 or h <= 0 or w > MAX_IMAGE_DIMENSION or h > MAX_IMAGE_DIMENSION or w * h > MAX_IMAGE_PIXELS:
            return 'image/gif', {'width': w, 'height': h}, 'image-pixel-budget-exceeded'
        # Bound frame count by counting Image Descriptor / Graphic Control Extensions
        frame_est = data.count(b'\x21\xf9\x04')
        if frame_est > MAX_GIF_FRAMES:
            return 'image/gif', {'width': w, 'height': h, 'frames': frame_est}, 'gif-frame-budget-exceeded'
        return 'image/gif', {'width': w, 'height': h, 'frames': max(1, frame_est), 'codec': 'gif'}, None

    # WebP
    if len(data) >= 30 and data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        chunk = data[12:16]
        w = h = 0
        if chunk == b'VP8X' and len(data) >= 30:
            w = 1 + int.from_bytes(data[24:27], 'little')
            h = 1 + int.from_bytes(data[27:30], 'little')
        elif chunk == b'VP8 ' and len(data) >= 30:
            w = struct.unpack('<H', data[26:28])[0] & 0x3FFF
            h = struct.unpack('<H', data[28:30])[0] & 0x3FFF
        elif chunk == b'VP8L' and len(data) >= 25:
            bits = struct.unpack('<I', data[21:25])[0]
            w = (bits & 0x3FFF) + 1
            h = ((bits >> 14) & 0x3FFF) + 1
        if w and h and (w > MAX_IMAGE_DIMENSION or h > MAX_IMAGE_DIMENSION or w * h > MAX_IMAGE_PIXELS):
            return 'image/webp', {'width': w, 'height': h}, 'image-pixel-budget-exceeded'
        return 'image/webp', {'width': w, 'height': h, 'codec': 'webp'}, None

    # BMP
    if data[:2] == b'BM' and len(data) >= 26:
        w, h_signed = struct.unpack('<Ii', data[18:26])
        h = abs(h_signed)
        if w <= 0 or h <= 0 or w > MAX_IMAGE_DIMENSION or h > MAX_IMAGE_DIMENSION or w * h > MAX_IMAGE_PIXELS:
            return 'image/bmp', {'width': w, 'height': h}, 'image-pixel-budget-exceeded'
        return 'image/bmp', {'width': w, 'height': h, 'codec': 'bmp'}, None

    return None, {}, None


# ── Bounded Audio/Video Container Detector ───────────────────────────────────

def inspect_media_container(data: bytes, ext: str) -> Tuple[Optional[str], Optional[str], Dict[str, Any], Optional[str]]:
    """Detect real video/audio containers via magic signatures and reject playlist/external URL tricks."""
    head = data[:512]
    if _PLAYLIST_OR_EXT_MEDIA_RE.search(head):
        return None, None, {}, 'media-playlist-or-external-ref-rejected'

    # MP4 / MOV / M4A (ISO BMFF `ftyp`)
    if len(data) >= 12 and data[4:8] == b'ftyp':
        brand = data[8:12].decode('ascii', errors='ignore').strip()
        is_audio = brand in ('M4A', 'M4B', 'F4A') or ext in ('m4a', 'aac')
        if is_audio:
            return 'audio', 'audio/mp4', {'container': 'mp4', 'brand': brand, 'browser_playable': True, 'seekable': True}, None
        mime = 'video/quicktime' if brand == 'qt' or ext == 'mov' else 'video/mp4'
        return 'video', mime, {'container': 'mp4', 'brand': brand, 'browser_playable': mime == 'video/mp4', 'seekable': True}, None

    # WebM / Matroska (EBML header)
    if len(data) >= 4 and data[:4] == b'\x1a\x45\xdf\xa3':
        is_webm = b'webm' in data[:128].lower() or ext == 'webm'
        if ext in ('weba',):
            return 'audio', 'audio/webm', {'container': 'webm', 'browser_playable': True, 'seekable': True}, None
        return (
            'video',
            'video/webm' if is_webm else 'video/x-matroska',
            {'container': 'webm' if is_webm else 'matroska', 'browser_playable': is_webm, 'seekable': True},
            None,
        )

    # WAV (RIFF...WAVE)
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WAVE':
        meta: Dict[str, Any] = {'container': 'wav', 'browser_playable': True, 'seekable': True}
        if len(data) >= 44 and data[12:16] == b'fmt ':
            channels, sample_rate, byte_rate = struct.unpack('<HII', data[22:32])
            if byte_rate > 0:
                meta['channels'] = channels
                meta['sample_rate'] = sample_rate
                meta['duration_seconds'] = round(max(0.0, (len(data) - 44) / float(byte_rate)), 3)
        return 'audio', 'audio/wav', meta, None

    # OGG
    if len(data) >= 4 and data[:4] == b'OggS':
        if ext == 'ogv' or b'theora' in data[:128].lower():
            return 'video', 'video/ogg', {'container': 'ogg', 'browser_playable': True, 'seekable': True}, None
        return 'audio', 'audio/ogg', {'container': 'ogg', 'browser_playable': True, 'seekable': True}, None

    # FLAC
    if len(data) >= 4 and data[:4] == b'fLaC':
        return 'audio', 'audio/flac', {'container': 'flac', 'browser_playable': True, 'seekable': True}, None

    # MP3 (ID3 tag or MPEG sync frame)
    if len(data) >= 3 and (data[:3] == b'ID3' or (data[0] == 0xFF and (data[1] & 0xE0) == 0xE0)):
        return 'audio', 'audio/mpeg', {'container': 'mp3', 'browser_playable': True, 'seekable': True}, None

    return None, None, {}, None


def inspect_zip_office_file(file_path: Path) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Bounded disk-backed ZIP/Office security inspection on a single file handle (never loads full archive into RAM)."""
    max_total_uncompressed = (
        DEFAULT_ARCHIVE_BUDGET.max_xml_uncompressed_bytes
        + DEFAULT_ARCHIVE_BUDGET.max_media_uncompressed_bytes
    )
    arch_limits = ArchiveLimits(
        max_members=MAX_ZIP_MEMBERS,
        max_total_uncompressed_bytes=max_total_uncompressed,
        max_member_uncompressed_bytes=max_total_uncompressed,
        max_compression_ratio=MAX_ZIP_COMPRESSION_RATIO,
    )
    try:
        with open(file_path, 'rb') as fp:
            sig = fp.read(4)
            if sig not in (b'PK\x03\x04', b'PK\x05\x06'):
                return None, None, None
            fp.seek(0)
            with SafeZipArchive(fp, limits=arch_limits) as zf:
                infos = zf.infolist()
                xml_uncompressed = 0
                total_declared = 0
                seen_names = set()
                ct_bytes: Optional[bytes] = None
                odf_mime_bytes: Optional[bytes] = None
                for info in infos:
                    name = info.filename
                    seen_names.add(name)
                    low = name.lower()
                    if 'vbaproject' in low or 'activex' in low or 'externallinks/' in low:
                        return None, None, 'office-macro-or-external-link-rejected'
                    fsize = max(0, int(info.file_size))
                    total_declared += fsize
                    if total_declared > max_total_uncompressed:
                        return None, None, 'archive-uncompressed-limit-exceeded'
                    if (
                        fsize >= arch_limits.min_ratio_check_bytes
                        and info.compress_size > 0
                        and (fsize / float(info.compress_size)) > MAX_ZIP_COMPRESSION_RATIO
                    ):
                        return None, None, 'archive-bomb-ratio-exceeded'
                    if info.is_dir():
                        continue
                    if low.endswith(('.xml', '.rels', '.rdf')):
                        raw = zf.read_member(info, max_member_bytes=DEFAULT_ARCHIVE_BUDGET.max_member_read_bytes)
                        xml_uncompressed += len(raw)
                        if xml_uncompressed > DEFAULT_ARCHIVE_BUDGET.max_xml_uncompressed_bytes:
                            return None, None, 'archive-xml-uncompressed-limit-exceeded'
                        try:
                            decoded = decode_xml_bytes_strict(raw, name, max_bytes=DEFAULT_ARCHIVE_BUDGET.max_member_read_bytes)
                        except SafeXmlError:
                            return None, None, 'office-unsafe-xml-or-external-ref'
                        decoded_utf8 = decoded.encode('utf-8')
                        if (
                            SCAN_DENY_RE.search(raw)
                            or SCAN_DENY_RE.search(decoded_utf8)
                            or _TARGET_MODE_EXT_RE.search(decoded_utf8)
                        ):
                            return None, None, 'office-unsafe-xml-or-external-ref'
                        if name == '[Content_Types].xml':
                            ct_bytes = decoded_utf8
                        elif low == 'meta-inf/manifest.xml':
                            try:
                                mtree = parse_xml_strict(raw, name, max_bytes=DEFAULT_ARCHIVE_BUDGET.max_member_read_bytes)
                            except SafeXmlError:
                                return None, None, 'office-unsafe-xml-or-external-ref'
                            for mnode in mtree.iter():
                                if mnode.tag.split('}')[-1].lower() in (
                                    'encryption-data',
                                    'algorithm',
                                    'key-derivation',
                                    'start-key-generation',
                                ):
                                    return None, None, 'archive-encrypted-rejected'
                    elif name == 'mimetype':
                        odf_mime_bytes = zf.read_member(info, max_member_bytes=1024)
                    else:
                        # Stream-verify non-XML/media members in O(1) RAM to defeat spoofed file_size & ratio bombs
                        for _chunk in zf.iter_member_chunks(info):
                            pass
                if '[Content_Types].xml' in seen_names:
                    ct = ct_bytes if ct_bytes is not None else b''
                    if b'presentationml' in ct or 'ppt/presentation.xml' in seen_names:
                        return 'pptx', 'application/vnd.openxmlformats-officedocument.presentationml.presentation', None
                    if b'spreadsheetml' in ct or 'xl/workbook.xml' in seen_names:
                        return 'xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', None
                    if b'wordprocessingml' in ct or 'word/document.xml' in seen_names:
                        return 'docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', None
                if 'mimetype' in seen_names:
                    mt = (odf_mime_bytes or b'').strip().decode('ascii', errors='ignore').lower()
                    if mt in (
                        'application/vnd.oasis.opendocument.text',
                        'application/vnd.oasis.opendocument.presentation',
                        'application/vnd.oasis.opendocument.spreadsheet',
                    ):
                        if any(_odf_has_forbidden_path(i.filename, is_dir=i.is_dir()) for i in infos):
                            return None, None, 'office-macro-or-external-link-rejected'
                        if mt == 'application/vnd.oasis.opendocument.text':
                            return 'odt', mt, None
                        if mt == 'application/vnd.oasis.opendocument.presentation':
                            return 'odp', mt, None
                        if mt == 'application/vnd.oasis.opendocument.spreadsheet':
                            return 'ods', mt, None
            return None, None, 'archive-unrecognized-office-package'
    except SafeArchiveError as exc:
        if exc.code == 'archive-member-uncompressed-limit-exceeded':
            return None, None, 'archive-xml-member-too-large'
        if exc.code == 'archive-compression-ratio-bomb':
            return None, None, 'archive-bomb-ratio-exceeded'
        return None, None, exc.code
    except (BadZipFile, OSError, ValueError):
        return None, None, 'archive-corrupt-or-unreadable'


# ── Bounded Office Archive Safety & Detection ────────────────────────────────

def inspect_zip_office(data: bytes) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Inspect a ZIP container for Office formats (DOCX/PPTX/XLSX/ODT/ODP/ODS) with strict bomb/XXE/macro budgets."""
    if not data.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        return None, None, None
    arch_limits = ArchiveLimits(
        max_members=MAX_ZIP_MEMBERS,
        max_total_uncompressed_bytes=MAX_ZIP_UNCOMPRESSED_BYTES,
        max_member_uncompressed_bytes=MAX_ZIP_UNCOMPRESSED_BYTES,
        max_compression_ratio=MAX_ZIP_COMPRESSION_RATIO,
    )
    try:
        with SafeZipArchive(data, limits=arch_limits) as zf:
            infos = zf.infolist()
            total_uncompressed = 0
            seen_names = set()
            odf_mime_bytes: Optional[bytes] = None
            for info in infos:
                name = info.filename
                seen_names.add(name)
                low = name.lower()
                if 'vbaproject' in low or 'activex' in low or 'externallinks/' in low:
                    return None, None, 'office-macro-or-external-link-rejected'
                fsize = max(0, info.file_size)
                total_uncompressed += fsize
                if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
                    return None, None, 'archive-uncompressed-limit-exceeded'
                if (
                    fsize >= arch_limits.min_ratio_check_bytes
                    and info.compress_size > 0
                    and (fsize / float(info.compress_size)) > MAX_ZIP_COMPRESSION_RATIO
                ):
                    return None, None, 'archive-compression-ratio-bomb'
                if info.is_dir():
                    continue
                if name == 'mimetype':
                    odf_mime_bytes = zf.read_member(info, max_member_bytes=1024)
                else:
                    # Stream-verify every member in bounded chunks to defeat spoofed file_size & ratio bombs
                    for _chunk in zf.iter_member_chunks(info):
                        pass

            # ODF formats carry a literal `mimetype` member
            if 'mimetype' in seen_names:
                mt = (odf_mime_bytes or b'').decode('ascii', errors='ignore').strip()
                odf_map = {
                    'application/vnd.oasis.opendocument.text': ('odt', mt),
                    'application/vnd.oasis.opendocument.presentation': ('odp', mt),
                    'application/vnd.oasis.opendocument.spreadsheet': ('ods', mt),
                }
                if mt in odf_map:
                    if any(_odf_has_forbidden_path(i.filename, is_dir=i.is_dir()) for i in infos):
                        return None, None, 'office-macro-or-external-link-rejected'
                    return odf_map[mt][0], odf_map[mt][1], None

            # OOXML formats
            if 'word/document.xml' in seen_names:
                return 'docx', MIME_BY_FORMAT['docx'], None
            if 'ppt/presentation.xml' in seen_names:
                return 'pptx', MIME_BY_FORMAT['pptx'], None
            if 'xl/workbook.xml' in seen_names:
                return 'xlsx', MIME_BY_FORMAT['xlsx'], None
            return None, None, None
    except SafeArchiveError as exc:
        if exc.code in (
            'archive-member-limit-exceeded',
            'archive-encrypted-rejected',
            'archive-unsafe-path',
            'archive-symlink-rejected',
            'archive-duplicate-member',
            'archive-uncompressed-limit-exceeded',
            'archive-compression-ratio-bomb',
            'archive-spoofed-file-size',
            'archive-overlapping-entries-forbidden',
        ):
            return None, None, exc.code
        return None, None, 'archive-corrupted'
    except (BadZipFile, RuntimeError, ValueError, zlib.error, EOFError):
        return None, None, 'archive-corrupted'


# ── Master Real-Format Detector ──────────────────────────────────────────────

def detect_real_format(
    filename: str,
    data: bytes,
    *,
    declared_mime: Optional[str] = None,
) -> FormatDetectionResult:
    """Determine true format from magic bytes + container + UTF-8 verification; extensions are hints only."""
    ext = _ext_of(filename)

    # 1. Reject disguised native executables immediately
    if any(data.startswith(sig) for sig in _EXECUTABLE_MAGICS):
        return FormatDetectionResult(
            format='binary',
            mime_type='application/octet-stream',
            is_text=False,
            safe_for_preview=False,
            safety_reason='executable-binary-blocked',
            conflict_detected=bool(ext and ext not in ('bin', 'exe', 'so', 'dylib', 'wasm')),
        )

    # 2. PDF
    if data.startswith(b'%PDF-'):
        has_active = bool(_PDF_ACTIVE_RE.search(data))
        is_encrypted = b'/Encrypt' in data
        page_est = max(1, len(re.findall(rb'/Type\s*/Page\b(?!s)', data))) if data else 0
        if is_encrypted:
            return FormatDetectionResult(
                format='pdf',
                mime_type='application/pdf',
                is_text=False,
                safe_for_preview=False,
                safety_reason='pdf-encrypted-rejected',
                media_metadata={'encrypted': True},
            )
        return FormatDetectionResult(
            format='pdf',
            mime_type='application/pdf',
            is_text=False,
            safe_for_preview=True,
            safety_reason='active-pdf-sanitized-render-only' if has_active else 'ok',
            conflict_detected=bool(ext and ext != 'pdf'),
            media_metadata={
                'has_active_content': has_active,
                'estimated_pages': min(page_est, HARD_MAX_PAGES),
            },
        )

    # 3. Raster Images (magic verified)
    img_mime, img_meta, img_err = inspect_image_header(data)
    if img_mime is not None:
        if img_err is not None:
            return FormatDetectionResult(
                format='image',
                mime_type=img_mime,
                is_text=False,
                safe_for_preview=False,
                safety_reason=img_err,
                media_metadata=img_meta,
            )
        return FormatDetectionResult(
            format='image',
            mime_type=img_mime,
            is_text=False,
            safe_for_preview=True,
            conflict_detected=bool(ext and ext not in _IMAGE_EXTS),
            media_metadata=img_meta,
        )

    # 4. Office containers (DOCX/PPTX/XLSX/ODT/ODP/ODS)
    if data.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        off_fmt, off_mime, off_err = inspect_zip_office(data)
        if off_err is not None:
            return FormatDetectionResult(
                format=off_fmt or 'binary',
                mime_type=off_mime or 'application/octet-stream',
                is_text=False,
                safe_for_preview=False,
                safety_reason=off_err,
            )
        if off_fmt is not None and off_mime is not None:
            return FormatDetectionResult(
                format=off_fmt,
                mime_type=off_mime,
                is_text=False,
                safe_for_preview=True,
                conflict_detected=bool(ext and ext != off_fmt),
            )
        return FormatDetectionResult(
            format='binary',
            mime_type='application/zip',
            is_text=False,
            safe_for_preview=True,
            safety_reason='unknown-zip-binary-fallback',
        )

    # 5. Video / Audio containers
    m_kind, m_mime, m_meta, m_err = inspect_media_container(data, ext)
    if m_err is not None:
        return FormatDetectionResult(
            format='binary',
            mime_type='application/octet-stream',
            is_text=False,
            safe_for_preview=False,
            safety_reason=m_err,
        )
    if m_kind is not None and m_mime is not None:
        expected_exts = _VIDEO_EXTS if m_kind == 'video' else _AUDIO_EXTS
        return FormatDetectionResult(
            format=m_kind,
            mime_type=m_mime,
            is_text=False,
            safe_for_preview=True,
            conflict_detected=bool(ext and ext not in expected_exts and ext not in _VIDEO_EXTS and ext not in _AUDIO_EXTS),
            media_metadata=m_meta,
        )

    # 6. UTF-8 Textual Formats (no NUL bytes)
    if b'\x00' in data:
        return FormatDetectionResult(
            format='binary',
            mime_type='application/octet-stream',
            is_text=False,
            safe_for_preview=True,
            safety_reason='binary-content',
            conflict_detected=bool(ext in (_CODE_EXTS | _TEXT_EXTS | _MARKDOWN_EXTS | _HTML_EXTS | _JSON_EXTS | _YAML_EXTS | {'svg', 'csv', 'tsv'})),
        )

    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return FormatDetectionResult(
            format='binary',
            mime_type='application/octet-stream',
            is_text=False,
            safe_for_preview=True,
            safety_reason='non-utf8-binary-fallback',
        )

    stripped = text.lstrip()
    low_head = stripped[:256].lower()

    # Check if extension claimed a binary format (e.g. .png/.pdf/.docx/.mp4) while payload is text -> conflict!
    if ext in (_IMAGE_EXTS | _VIDEO_EXTS | _AUDIO_EXTS | {'pdf', 'docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'}):
        return FormatDetectionResult(
            format='binary',
            mime_type='application/octet-stream',
            is_text=False,
            safe_for_preview=False,
            safety_reason='extension-magic-mismatch',
            conflict_detected=True,
        )

    # SVG
    if ext == 'svg' or low_head.startswith('<svg') or ('<svg' in low_head and low_head.startswith('<?xml')):
        return FormatDetectionResult(format='svg', mime_type='image/svg+xml', is_text=True, safe_for_preview=True)

    # HTML
    if (
        ext in _HTML_EXTS
        or low_head.startswith('<!doctype html')
        or low_head.startswith('<html')
        or (declared_mime == 'text/html' and '<' in low_head)
    ):
        return FormatDetectionResult(format='html', mime_type='text/html; charset=utf-8', is_text=True, safe_for_preview=True)

    # Markdown
    if ext in _MARKDOWN_EXTS or declared_mime == 'text/markdown':
        return FormatDetectionResult(format='markdown', mime_type='text/markdown; charset=utf-8', is_text=True, safe_for_preview=True)

    # JSON
    if ext in _JSON_EXTS or declared_mime == 'application/json':
        return FormatDetectionResult(format='json', mime_type='application/json; charset=utf-8', is_text=True, safe_for_preview=True)

    # YAML
    if ext in _YAML_EXTS or declared_mime in ('application/yaml', 'text/yaml', 'application/x-yaml'):
        if _DANGEROUS_YAML_TAG_RE.search(text):
            return FormatDetectionResult(
                format='yaml',
                mime_type='application/yaml; charset=utf-8',
                is_text=True,
                safe_for_preview=False,
                safety_reason='yaml-dangerous-tag-rejected',
            )
        return FormatDetectionResult(format='yaml', mime_type='application/yaml; charset=utf-8', is_text=True, safe_for_preview=True)

    # CSV / TSV
    if ext == 'csv' or declared_mime == 'text/csv':
        return FormatDetectionResult(format='csv', mime_type='text/csv; charset=utf-8', is_text=True, safe_for_preview=True)
    if ext == 'tsv' or declared_mime == 'text/tab-separated-values':
        return FormatDetectionResult(format='tsv', mime_type='text/tab-separated-values; charset=utf-8', is_text=True, safe_for_preview=True)

    # Code vs Plain Text
    if ext in _CODE_EXTS:
        return FormatDetectionResult(format='code', mime_type='text/plain; charset=utf-8', is_text=True, safe_for_preview=True)
    if ext in _TEXT_EXTS or not ext:
        return FormatDetectionResult(format='text', mime_type='text/plain; charset=utf-8', is_text=True, safe_for_preview=True)
    return FormatDetectionResult(format='code', mime_type='text/plain; charset=utf-8', is_text=True, safe_for_preview=True)


# ── BP03R3 Content Re-Check Before Write / Preview ───────────────────────────

def check_content_safety(data: bytes, fmt: str, *, subject: str) -> Tuple[str, str, str]:
    """Run BP03R3 content inspection; returns tri-state `(outcome, reason, closure_digest)`.

    `outcome` is strictly one of `'passed' | 'unresolved' | 'failed'`.
    Never upgrades `'unresolved'` into `'passed'`. Already-confirmed `'failed'`
    findings take precedence over subsequent timeouts.
    """
    if SCAN_DENY_RE.search(data):
        return 'failed', 'bp03r3-blocked-signature', ''

    if fmt == 'yaml':
        try:
            txt = data.decode('utf-8-sig')
        except UnicodeDecodeError:
            return 'failed', 'bp03r3-invalid-utf8', ''
        if _DANGEROUS_YAML_TAG_RE.search(txt):
            return 'failed', 'bp03r3-unsafe-yaml-tag', ''

    if fmt == 'json':
        if len(data) > 2 * 1024 * 1024:
            # Oversized JSON skips recursive json.loads(); never masquerade as validated JSON `passed`.
            if b'\x00' in data:
                return 'failed', 'bp03r3-invalid-json-nul', ''
            try:
                data.decode('utf-8-sig')
            except UnicodeDecodeError:
                return 'failed', 'bp03r3-invalid-utf8', ''
            if SCAN_PRIVATE_RE.search(data):
                return 'failed', 'bp03r3-blocked-signature', ''
            return 'unresolved', 'large-json-structure-unvalidated', hashlib.sha256(data).hexdigest()
        try:
            txt = data.decode('utf-8-sig')
            if txt.strip():
                _validate_json_depth(json.loads(txt), 0)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
            return 'failed', f'bp03r3-invalid-json:{exc}', ''

    rep_map = {
        'html': 'utf8-html',
        'svg': 'utf8-svg',
        'markdown': 'utf8-md',
        'code': 'utf8-txt',
        'text': 'utf8-txt',
        'json': 'utf8-json',
        'yaml': 'utf8-yaml',
        'csv': 'utf8-csv',
        'tsv': 'utf8-tsv',
        'docx': 'ooxml-docx',
        'pptx': 'ooxml-pptx',
        'xlsx': 'ooxml-xlsx',
        'odt': 'odf-odt',
        'odp': 'odf-odp',
        'ods': 'odf-ods',
        'pdf': 'pdf',
    }
    rep = rep_map.get(fmt)
    if rep in ('utf8-txt', 'utf8-md', 'utf8-json', 'utf8-yaml', 'utf8-csv', 'utf8-tsv'):
        obs = inspect_content(data, rep, subject=subject)
        return obs.outcome, obs.reason, obs.closure
    if rep in ('utf8-html', 'utf8-svg'):
        if _HTML_DTD_UNSAFE_RE.search(data):
            return 'failed', 'bp03r3-unsafe-dtd-or-entity', ''
        obs = inspect_content(data, rep, subject=subject)
        return obs.outcome, obs.reason, obs.closure
    if rep and rep.startswith(('ooxml-', 'odf-')):
        _, _, err = inspect_zip_office(data)
        if err is not None:
            return 'failed', err, ''
        obs = inspect_content(data, rep, subject=subject)
        return obs.outcome, obs.reason, obs.closure
    if fmt == 'pdf':
        if b'/Encrypt' in data:
            return 'failed', 'pdf-encrypted-rejected', ''
        obs = inspect_content(data, 'pdf', subject=subject)
        return obs.outcome, obs.reason, obs.closure
    if fmt == 'image':
        if data.startswith(b'\x89PNG\r\n\x1a\n'):
            if valid_image(data, 'png'):
                closure = hashlib.sha256(b'png\0' + hashlib.sha256(data).digest()).hexdigest()
                return 'passed', 'inspected', closure
            if SCAN_PRIVATE_RE.search(data):
                return 'failed', 'bp03r3-blocked-signature', ''
            return 'unresolved', 'image-decode-unverified', ''
        if SCAN_PRIVATE_RE.search(data):
            return 'failed', 'bp03r3-blocked-signature', ''
        return 'unresolved', 'format-header-inspected-only', ''
    # Never default-return `passed` for uninspected binary/media containers (ADR-BP03R3-004).
    if SCAN_PRIVATE_RE.search(data):
        return 'failed', 'bp03r3-blocked-signature', ''
    return 'unresolved', 'format-header-inspected-only', ''


def validate_png_bytes(data: bytes) -> bool:
    """Strictly verify PNG signature, IHDR, CRCs, zlib decompression budget, and IEND."""
    return valid_image(data, 'png')


# ── Header-Based Detection & Stateful Streaming Content Scanner ──────────────

def detect_real_format_from_header(
    filename: str,
    head_bytes: bytes,
    total_bytes: int,
    *,
    declared_mime: Optional[str] = None,
) -> FormatDetectionResult:
    """Detect real format using only a bounded header prefix (<= 64 KiB) for large streams."""
    ext = _ext_of(filename)
    if any(head_bytes.startswith(sig) for sig in _EXECUTABLE_MAGICS):
        return FormatDetectionResult(
            format='binary',
            mime_type='application/octet-stream',
            is_text=False,
            safe_for_preview=False,
            safety_reason='executable-binary-blocked',
            conflict_detected=bool(ext and ext not in ('bin', 'exe', 'so', 'dylib', 'wasm')),
        )
    if head_bytes.startswith(b'%PDF-'):
        return FormatDetectionResult(
            format='pdf',
            mime_type='application/pdf',
            is_text=False,
            safe_for_preview=True,
            safety_reason='ok',
            conflict_detected=bool(ext and ext != 'pdf'),
            media_metadata={'estimated_pages': 0, 'stream_detected': True},
        )
    if head_bytes.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        office_ext_map = {
            'docx': ('docx', MIME_BY_FORMAT['docx']),
            'pptx': ('pptx', MIME_BY_FORMAT['pptx']),
            'xlsx': ('xlsx', MIME_BY_FORMAT['xlsx']),
            'odt': ('odt', MIME_BY_FORMAT['odt']),
            'odp': ('odp', MIME_BY_FORMAT['odp']),
            'ods': ('ods', MIME_BY_FORMAT['ods']),
        }
        if ext in office_ext_map:
            o_fmt, o_mime = office_ext_map[ext]
            return FormatDetectionResult(format=o_fmt, mime_type=o_mime, is_text=False, safe_for_preview=True)
        return FormatDetectionResult(
            format='binary', mime_type='application/zip', is_text=False, safe_for_preview=True, safety_reason='unknown-zip-binary-fallback'
        )
    img_mime, img_meta, img_err = inspect_image_header(head_bytes)
    if img_mime is not None:
        if img_err is not None and img_err != 'malformed-jpeg-no-sof':
            return FormatDetectionResult(
                format='image', mime_type=img_mime, is_text=False, safe_for_preview=False, safety_reason=img_err, media_metadata=img_meta
            )
        return FormatDetectionResult(
            format='image', mime_type=img_mime, is_text=False, safe_for_preview=True, media_metadata=img_meta
        )
    m_kind, m_mime, m_meta, m_err = inspect_media_container(head_bytes, ext)
    if m_err is not None:
        return FormatDetectionResult(format='binary', mime_type='application/octet-stream', is_text=False, safe_for_preview=False, safety_reason=m_err)
    if m_kind is not None and m_mime is not None:
        return FormatDetectionResult(format=m_kind, mime_type=m_mime, is_text=False, safe_for_preview=True, media_metadata=m_meta)
    if b'\x00' in head_bytes:
        return FormatDetectionResult(format='binary', mime_type='application/octet-stream', is_text=False, safe_for_preview=True, safety_reason='binary-content')
    # Trim up to 3 trailing bytes if the prefix cut through a multibyte UTF-8 codepoint
    sample = head_bytes
    utf8_ok = False
    for trim in range(4):
        cand = sample if trim == 0 else sample[:-trim]
        try:
            cand.decode('utf-8-sig')
            sample = cand
            utf8_ok = True
            break
        except UnicodeDecodeError:
            continue
    if not utf8_ok:
        return FormatDetectionResult(format='binary', mime_type='application/octet-stream', is_text=False, safe_for_preview=True, safety_reason='non-utf8-binary-fallback')
    if ext in (_IMAGE_EXTS | _VIDEO_EXTS | _AUDIO_EXTS | {'pdf', 'docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods'}):
        return FormatDetectionResult(format='binary', mime_type='application/octet-stream', is_text=False, safe_for_preview=False, safety_reason='extension-magic-mismatch', conflict_detected=True)
    text_head = sample.decode('utf-8-sig', errors='ignore').lstrip()[:256].lower()
    if ext == 'svg' or text_head.startswith('<svg') or ('<svg' in text_head and text_head.startswith('<?xml')):
        return FormatDetectionResult(format='svg', mime_type='image/svg+xml', is_text=True, safe_for_preview=True)
    if ext in _HTML_EXTS or text_head.startswith('<!doctype html') or text_head.startswith('<html'):
        return FormatDetectionResult(format='html', mime_type='text/html; charset=utf-8', is_text=True, safe_for_preview=True)
    if ext in _MARKDOWN_EXTS:
        return FormatDetectionResult(format='markdown', mime_type='text/markdown; charset=utf-8', is_text=True, safe_for_preview=True)
    if ext in _JSON_EXTS:
        return FormatDetectionResult(format='json', mime_type='application/json; charset=utf-8', is_text=True, safe_for_preview=True)
    if ext in _YAML_EXTS:
        return FormatDetectionResult(format='yaml', mime_type='application/yaml; charset=utf-8', is_text=True, safe_for_preview=True)
    if ext == 'csv':
        return FormatDetectionResult(format='csv', mime_type='text/csv; charset=utf-8', is_text=True, safe_for_preview=True)
    if ext == 'tsv':
        return FormatDetectionResult(format='tsv', mime_type='text/tab-separated-values; charset=utf-8', is_text=True, safe_for_preview=True)
    if ext in _TEXT_EXTS or not ext:
        return FormatDetectionResult(format='text', mime_type='text/plain; charset=utf-8', is_text=True, safe_for_preview=True)
    return FormatDetectionResult(format='code', mime_type='text/plain; charset=utf-8', is_text=True, safe_for_preview=True)


# Stateful incremental signature detector handling cross-chunk boundaries without assuming fixed 512B cap
_FIXED_DENY_TOKENS: Tuple[bytes, ...] = (
    b'eicar-standard-antivirus-test-file',
    b'vbaproject',
    b'application/vnd.ms-office.activex',
)
_PRIVATE_KEY_HEADER_RE = re.compile(rb'-----BEGIN [^\r\n]*PRIVATE KEY', re.I)
_BEARER_SCAN_RE = re.compile(rb'Bearer [A-Za-z0-9._-]{24,}', re.I)
_AKIA_SCAN_RE = re.compile(rb'AKIA[A-Z0-9]{16}', re.I)
_TARGET_MODE_EXT_RE = re.compile(rb'TargetMode\s*=\s*["\x27]External', re.I)
_DOCTYPE_SYS_RE = re.compile(rb'<!(?:ENTITY|DOCTYPE\s+[^>]*SYSTEM)', re.I)
_PDF_ACTIVE_STREAM_RE = re.compile(rb'/(?:JavaScript|JS|Launch|OpenAction|AA|EmbeddedFile|Encrypt|RichMedia|URI|ObjStm)\b')
_YAML_DANGEROUS_BYTES_RE = re.compile(rb'!!(?:python|ruby|perl|java|js|php|exec|map:)|!<tag:yaml\.org,2002:python', re.I)


class StreamingContentScanner:
    """Stateful O(1)-memory BP03R3 scanner covering chunk-split literals, UTF-8, NUL, and coverage proof."""

    def __init__(self, fmt: str, *, subject: str, timeout_seconds: float = 30.0) -> None:
        self._fmt = fmt
        self._subject = subject
        self._timeout = max(0.5, float(timeout_seconds))
        self._started = time.monotonic()
        self._sha = hashlib.sha256()
        self._total_bytes = 0
        self._failed_reason: Optional[str] = None
        self._timed_out = False
        self._has_nul = False
        self._utf8_invalid = False
        self._utf8_tail = b''
        # Maintain 16 KiB overlap tail for finite-span signatures & regexes
        self._tail = b''
        self._max_tail = 16 * 1024
        # Stateful scanners for unbounded-span patterns (PEM BEGIN..PRIVATE KEY, <!DOCTYPE..SYSTEM, TargetMode..External)
        self._in_begin_hdr = False
        self._begin_tail = b''
        self._in_doctype = False
        self._doctype_tail = b''
        self._target_mode_stage = 0  # 0=idle, 1=saw targetmode, 2=saw '=', 3=saw quote, 4=matching 'external'
        self._target_mode_pos = 0
        self._saw_pdf_stream = False
        self._saw_pdf_hash = False
        self._saw_pdf_encrypt = False
        self._saw_pdf_active = False

    def _feed_unbounded_stateful(self, combined: bytes, start_idx: int) -> None:
        """Advance stateful matchers strictly over newly arrived bytes `combined[start_idx:]`."""
        new_bytes = combined[start_idx:]
        up_new = new_bytes.upper()
        # Small boundary slice (`<= 16 B` before `start_idx`) catches tokens split across chunk edges
        edge_lo = max(0, start_idx - 12)
        up_edge = combined[edge_lo:].upper()
        edge_delta = start_idx - edge_lo
        # 1. Arbitrarily long `-----BEGIN ... PRIVATE KEY` on one line
        i = 0
        n = len(up_new)
        while i < n:
            if self._in_begin_hdr:
                nl_r = up_new.find(b'\r', i)
                nl_n = up_new.find(b'\n', i)
                cands = [x for x in (nl_r, nl_n) if x >= 0]
                end = min(cands) if cands else n
                seg = self._begin_tail + up_new[i:end]
                if b'PRIVATE KEY' in seg:
                    self._failed_reason = 'bp03r3-blocked-signature'
                    return
                if cands:
                    self._in_begin_hdr = False
                    self._begin_tail = b''
                    i = end + 1
                else:
                    self._begin_tail = seg[-32:]
                    break
            else:
                rel = up_edge.find(b'-----BEGIN', max(0, edge_delta + i - 10))
                if rel < 0:
                    break
                after = max(i, rel + 10 - edge_delta)
                self._in_begin_hdr = True
                self._begin_tail = b''
                i = after

        # 2. Arbitrarily long `<!DOCTYPE ... SYSTEM`
        j = 0
        while j < n:
            if self._in_doctype:
                gt = up_new.find(b'>', j)
                end = gt if gt >= 0 else n
                seg = self._doctype_tail + up_new[j:end]
                if b'SYSTEM' in seg:
                    self._failed_reason = 'bp03r3-blocked-signature'
                    return
                if gt >= 0:
                    self._in_doctype = False
                    self._doctype_tail = b''
                    j = gt + 1
                else:
                    self._doctype_tail = seg[-16:]
                    break
            else:
                rel = up_edge.find(b'<!DOCTYPE', max(0, edge_delta + j - 10))
                if rel < 0:
                    break
                after_pos = rel + 9
                if after_pos < len(up_edge) and up_edge[after_pos:after_pos + 1] in (b' ', b'\t', b'\r', b'\n'):
                    self._in_doctype = True
                    self._doctype_tail = b''
                    j = max(j, after_pos + 1 - edge_delta)
                else:
                    break

        # 3. Arbitrarily spaced `TargetMode\s*=\s*["']External` (provably terminating; catches chunk-split token)
        ext_tok = b'EXTERNAL'
        idx = 0
        search_from = max(0, edge_delta - 9)
        while idx < n:
            if self._target_mode_stage == 0:
                min_pos = max(search_from, edge_delta + idx - (9 if idx == 0 else 0))
                rel = up_edge.find(b'TARGETMODE', min_pos)
                if rel < 0:
                    break
                search_from = rel + 10
                self._target_mode_stage = 1
                idx = max(idx, rel + 10 - edge_delta)
                continue
            b = up_new[idx]
            if self._target_mode_stage == 1:
                if b not in (32, 9, 10, 13):
                    if b == ord('='):
                        self._target_mode_stage = 2
                        idx += 1
                    else:
                        self._target_mode_stage = 0
                        search_from = max(search_from, edge_delta + idx)
                        if b != ord('T'):
                            idx += 1
                    continue
            elif self._target_mode_stage == 2:
                if b not in (32, 9, 10, 13):
                    if b in (34, 39):
                        self._target_mode_stage = 3
                        self._target_mode_pos = 0
                        idx += 1
                    else:
                        self._target_mode_stage = 0
                        search_from = max(search_from, edge_delta + idx)
                        if b != ord('T'):
                            idx += 1
                    continue
            elif self._target_mode_stage == 3:
                if b == ext_tok[self._target_mode_pos]:
                    self._target_mode_pos += 1
                    if self._target_mode_pos == len(ext_tok):
                        self._failed_reason = 'bp03r3-blocked-signature'
                        return
                    idx += 1
                    continue
                self._target_mode_stage = 0
                search_from = max(search_from, edge_delta + idx)
                if b != ord('T'):
                    idx += 1
                continue
            idx += 1

    def feed(self, chunk: bytes) -> None:
        if not chunk:
            return
        self._sha.update(chunk)
        self._total_bytes += len(chunk)
        if time.monotonic() - self._started >= self._timeout:
            self._timed_out = True
        if self._failed_reason is not None:
            return

        if b'\x00' in chunk:
            self._has_nul = True

        # Incremental strict UTF-8 check for text formats
        if self._fmt in ('code', 'text', 'markdown', 'json', 'yaml', 'csv', 'tsv', 'html', 'svg') and not self._utf8_invalid:
            data = self._utf8_tail + chunk
            if self._total_bytes == len(chunk) and data.startswith(b'\xef\xbb\xbf'):
                data = data[3:]
            # Try decoding while preserving incomplete trailing sequence (up to 3 bytes)
            ok = False
            for trim in range(4):
                cand = data if trim == 0 else data[:-trim]
                try:
                    cand.decode('utf-8')
                    self._utf8_tail = b'' if trim == 0 else data[-trim:]
                    ok = True
                    break
                except UnicodeDecodeError as exc:
                    if trim == 0 and exc.reason != 'unexpected end of data':
                        break
                    continue
            if not ok:
                self._utf8_invalid = True

        # Windowed scan with 16 KiB overlap for finite-span signatures + unbounded stateful trackers
        tail_len = len(self._tail)
        combined = self._tail + chunk
        if (
            SCAN_DENY_RE.search(combined)
            or SCAN_PRIVATE_RE.search(combined)
            or _PRIVATE_KEY_HEADER_RE.search(combined)
            or _BEARER_SCAN_RE.search(combined)
            or _AKIA_SCAN_RE.search(combined)
            or _TARGET_MODE_EXT_RE.search(combined)
            or _DOCTYPE_SYS_RE.search(combined)
        ):
            self._failed_reason = 'bp03r3-blocked-signature'
            return
        low = combined.lower()
        for tok in _FIXED_DENY_TOKENS:
            if tok in low:
                self._failed_reason = 'bp03r3-blocked-signature'
                return
        self._feed_unbounded_stateful(combined, tail_len)
        if self._failed_reason is not None:
            return

        if self._fmt == 'yaml' and _YAML_DANGEROUS_BYTES_RE.search(combined):
            self._failed_reason = 'bp03r3-unsafe-yaml-tag'
            return
        if self._fmt == 'pdf':
            if b'/Encrypt' in combined:
                self._saw_pdf_encrypt = True
                self._failed_reason = 'pdf-encrypted-rejected'
                return
            if _PDF_ACTIVE_STREAM_RE.search(combined):
                self._saw_pdf_active = True
                self._failed_reason = 'active-pdf'
                return
            if b'stream' in combined:
                self._saw_pdf_stream = True
            if b'#' in chunk:
                self._saw_pdf_hash = True

        self._tail = combined[-self._max_tail:]

    def finalize(self, *, expected_bytes: Optional[int] = None) -> Tuple[str, str, str, str]:
        """Return `(outcome, reason, closure_digest, total_sha256)`.

        Confirmed `failed` findings ALWAYS take precedence over timeout/unresolved.
        """
        digest = self._sha.hexdigest()
        closure = hashlib.sha256(self._fmt.encode('utf-8') + b'\0' + self._sha.digest()).hexdigest()
        if self._failed_reason is not None:
            return 'failed', self._failed_reason, closure, digest
        if expected_bytes is not None and self._total_bytes != expected_bytes:
            return 'unresolved', 'truncated-stream-eof', closure, digest
        if self._timed_out:
            return 'unresolved', 'timeout', closure, digest
        if self._fmt in ('code', 'text', 'markdown', 'yaml', 'csv', 'tsv'):
            if self._has_nul:
                return 'unresolved', 'binary-text', closure, digest
            if self._utf8_invalid or self._utf8_tail:
                return 'failed', 'bp03r3-invalid-utf8', closure, digest
            return 'passed', 'inspected', closure, digest
        if self._fmt == 'json':
            if self._has_nul:
                return 'unresolved', 'binary-text', closure, digest
            if self._utf8_invalid or self._utf8_tail:
                return 'failed', 'bp03r3-invalid-utf8', closure, digest
            # Large streaming JSON skips recursive syntax/depth parsing -> honest `unresolved`
            return 'unresolved', 'large-json-structure-unvalidated', closure, digest
        if self._fmt in ('html', 'svg'):
            return 'unresolved', 'large-markup-closure-unverified', closure, digest
        if self._fmt == 'pdf':
            if self._saw_pdf_encrypt or self._saw_pdf_active:
                return 'failed', 'active-pdf', closure, digest
            if self._saw_pdf_stream or self._saw_pdf_hash:
                return 'unresolved', 'unsupported-pdf-region', closure, digest
            return 'passed', 'inspected', closure, digest
        # Binary, video, audio, large images, Office > inline budget: require dedicated parser for `passed`
        return 'unresolved', 'format-header-inspected-only', closure, digest


# ── Strict Half-Open `[start_byte, end_byte)` UTF-8 Windowing & Search ───────

def _is_utf8_cont(b: int) -> bool:
    return 0x80 <= b <= 0xBF


def _utf8_char_len(lead: int) -> int:
    if lead < 0x80:
        return 1
    if 0xC2 <= lead <= 0xDF:
        return 2
    if 0xE0 <= lead <= 0xEF:
        return 3
    if 0xF0 <= lead <= 0xF4:
        return 4
    return 0


def align_utf8_window_slice(
    read_range_fn: Callable[[int, int], bytes],
    total_bytes: int,
    *,
    offset: int,
    limit: int,
    mode: str = 'window',
) -> Dict[str, Any]:
    """Read a strictly non-overlapping, non-duplicating UTF-8 window `[start_byte, end_byte)`.

    Extra context bytes (`<= 3`) are inspected solely to find codepoint boundaries and are
    NEVER included in the returned text; `next_offset` always equals `end_byte`.
    """
    safe_total = max(0, int(total_bytes))
    safe_limit = max(4, min(int(limit), 256 * 1024))
    if safe_total == 0:
        return {
            'mode': mode,
            'start_byte': 0,
            'end_byte': 0,
            'total_bytes': 0,
            'prev_offset': 0,
            'next_offset': 0,
            'bof': True,
            'eof': True,
            'text': '',
            'truncated_line': False,
        }

    if mode == 'head':
        raw_start = 0
    elif mode == 'tail':
        raw_start = max(0, safe_total - safe_limit)
    else:
        raw_start = max(0, min(int(offset), safe_total))

    if raw_start >= safe_total:
        return {
            'mode': mode,
            'start_byte': safe_total,
            'end_byte': safe_total,
            'total_bytes': safe_total,
            'prev_offset': max(0, safe_total - safe_limit),
            'next_offset': safe_total,
            'bof': False,
            'eof': True,
            'text': '',
            'truncated_line': False,
        }

    raw_end = min(safe_total, raw_start + safe_limit)
    ctx_start = max(0, raw_start - 3)
    ctx_end = min(safe_total, raw_end + 3)
    buf = read_range_fn(ctx_start, ctx_end - 1)
    if len(buf) != (ctx_end - ctx_start):
        raise ValueError('text-window-short-read')

    # Advance start to a valid UTF-8 codepoint boundary (skipping up to 3 continuation bytes inside window)
    rel_start = raw_start - ctx_start
    rel_end = raw_end - ctx_start
    while rel_start < rel_end and _is_utf8_cont(buf[rel_start]):
        rel_start += 1
    actual_start = ctx_start + rel_start

    # Trim incomplete trailing UTF-8 sequence starting inside [rel_start, rel_end) that extends past rel_end
    adj_end = rel_end
    if actual_start < raw_end and raw_end < safe_total:
        probe = rel_end - 1
        back = 0
        while probe >= rel_start and back < 3 and _is_utf8_cont(buf[probe]):
            probe -= 1
            back += 1
        if probe >= rel_start:
            needed = _utf8_char_len(buf[probe])
            if needed > (rel_end - probe):
                adj_end = probe
    actual_end = ctx_start + adj_end
    if actual_end < actual_start:
        actual_end = actual_start

    window_bytes = buf[rel_start:adj_end]
    # Strip UTF-8 BOM only at byte 0
    truncated_line = False
    if mode == 'tail' and actual_start > 0:
        nl = window_bytes.find(b'\n')
        if nl >= 0 and nl + 1 < len(window_bytes):
            actual_start += nl + 1
            window_bytes = window_bytes[nl + 1:]
        elif nl < 0:
            truncated_line = True
    try:
        text = window_bytes.decode('utf-8-sig' if actual_start == 0 else 'utf-8')
    except UnicodeDecodeError as exc:
        raise ValueError('text-window-invalid-utf8') from exc

    if '\n' not in text and (actual_end < safe_total or actual_start > 0):
        truncated_line = True

    return {
        'mode': mode,
        'start_byte': actual_start,
        'end_byte': actual_end,
        'total_bytes': safe_total,
        'prev_offset': max(0, actual_start - safe_limit),
        'next_offset': actual_end,
        'bof': actual_start == 0,
        'eof': actual_end >= safe_total,
        'text': text,
        'truncated_line': truncated_line,
    }


def _ascii_lower_bytes(data: bytes) -> bytes:
    """1:1 byte-length-preserving ASCII lowercase fold (avoids Unicode casefold offset drift)."""
    out = bytearray(data)
    for idx, val in enumerate(out):
        if 65 <= val <= 90:
            out[idx] = val + 32
    return bytes(out)


def search_stream_literal(
    iter_chunks_fn: Callable[[int, int], Iterator[bytes]],
    total_bytes: int,
    *,
    query: str,
    start_offset: int = 0,
    case_sensitive: bool = True,
    max_matches: int = 50,
    scan_budget_bytes: int = 16 * 1024 * 1024,
    time_budget_ms: int = 1500,
    cancel_check: Optional[Callable[[], None]] = None,
) -> Dict[str, Any]:
    """Bounded streaming literal search with exact byte offsets (case-sensitive or ASCII-folded)."""
    if not isinstance(query, str) or not query or len(query) > 256:
        raise ValueError('search-invalid-query')
    if not case_sensitive and not query.isascii():
        raise ValueError('search-non-ascii-case-insensitive-unsupported')
    q_bytes = query.encode('utf-8')
    needle = q_bytes if case_sensitive else _ascii_lower_bytes(q_bytes)
    safe_total = max(0, int(total_bytes))
    cur_start = max(0, min(int(start_offset), safe_total))
    safe_max = max(1, min(int(max_matches), 100))
    safe_budget = max(4096, min(int(scan_budget_bytes), 64 * 1024 * 1024))
    deadline = time.monotonic() + (max(100, min(int(time_budget_ms), 3000)) / 1000.0)
    scan_end = min(safe_total, cur_start + safe_budget)

    matches: List[Dict[str, Any]] = []
    if cur_start >= safe_total or not needle:
        return {
            'matches': [],
            'start_offset': cur_start,
            'next_offset': safe_total,
            'scanned_bytes': 0,
            'total_bytes': safe_total,
            'case_sensitive': case_sensitive,
            'eof': True,
        }

    ctx_pad = 96
    overlap = bytearray()
    overlap_offset = cur_start
    scanned = 0
    cursor_next = cur_start
    eof = False

    for chunk in iter_chunks_fn(cur_start, scan_end - 1):
        if cancel_check is not None:
            cancel_check()
        if time.monotonic() >= deadline:
            break
        if not chunk:
            continue
        buf = bytes(overlap) + chunk
        buf_folded = buf if case_sensitive else _ascii_lower_bytes(buf)
        base_pos = overlap_offset
        search_from = 0
        # Avoid re-reporting matches that already started before cur_start or previous reported end
        while len(matches) < safe_max:
            idx = buf_folded.find(needle, search_from)
            if idx < 0:
                break
            abs_pos = base_pos + idx
            if abs_pos >= cursor_next and abs_pos < scan_end:
                snip_l = max(0, idx - ctx_pad)
                snip_r = min(len(buf), idx + len(needle) + ctx_pad)
                snip_bytes = buf[snip_l:snip_r]
                # Trim incomplete UTF-8 at snippet edges
                while snip_bytes and _is_utf8_cont(snip_bytes[0]):
                    snip_bytes = snip_bytes[1:]
                matches.append({
                    'byte_offset': abs_pos,
                    'byte_length': len(needle),
                    'snippet': snip_bytes.decode('utf-8', errors='replace')[:240],
                })
                cursor_next = abs_pos + len(needle)
            search_from = idx + 1

        scanned += len(chunk)
        next_tail_len = min(len(buf), max(len(needle) - 1, 0) + ctx_pad)
        overlap = bytearray(buf[len(buf) - next_tail_len:])
        overlap_offset = base_pos + len(buf) - next_tail_len
        if len(matches) >= safe_max:
            break
        cursor_next = max(cursor_next, base_pos + len(buf) - max(len(needle) - 1, 0))

    if len(matches) >= safe_max:
        next_off = matches[-1]['byte_offset'] + matches[-1]['byte_length']
        eof = next_off >= safe_total
    elif cur_start + scanned >= safe_total:
        next_off = safe_total
        eof = True
    else:
        # Preserve `len(needle) - 1` overlap across scan-budget boundaries so split matches are never dropped (P1-18)
        raw_next = cur_start + scanned
        back = max(len(needle) - 1, 0)
        next_off = max(cur_start + 1, raw_next - back) if raw_next > cur_start else cur_start
        eof = next_off >= safe_total
    return {
        'matches': matches,
        'start_offset': cur_start,
        'next_offset': next_off,
        'scanned_bytes': scanned,
        'total_bytes': safe_total,
        'case_sensitive': case_sensitive,
        'eof': eof,
    }


def read_delimited_window_streaming(
    iter_chunks_fn: Callable[[int, int], Iterator[bytes]],
    total_bytes: int,
    *,
    delimiter: str = ',',
    offset: int = 0,
    limit: int = 200,
    checkpoint_offset: int = 0,
    checkpoint_record: int = 0,
    headers_hint: Optional[List[str]] = None,
    max_scan_bytes: int = 16 * 1024 * 1024,
    time_budget_ms: int = 2000,
) -> Dict[str, Any]:
    """Stream RFC 4180 CSV/TSV rows with strict per-field/record/scan budgets and safe record checkpoints."""
    safe_total = max(0, int(total_bytes))
    safe_offset = max(0, int(offset))
    safe_limit = max(1, min(int(limit), MAX_CSV_ROWS_PAGE))
    safe_scan = max(65536, min(int(max_scan_bytes), 64 * 1024 * 1024))
    deadline = time.monotonic() + (max(100, min(int(time_budget_ms), 5000)) / 1000.0)
    delim_b = delimiter.encode('utf-8')[0]

    if safe_total == 0:
        return {
            'sheet_name': 'Sheet1',
            'headers': [],
            'rows': [],
            'total_rows': 0,
            'total_rows_exact': True,
            'has_more': False,
            'offset': 0,
            'limit': safe_limit,
            'truncated': False,
            'has_formulas': False,
            'checkpoints': [],
        }

    scan_start = max(0, min(int(checkpoint_offset), safe_total))
    rec_no = max(0, int(checkpoint_record)) if scan_start > 0 else 0
    headers: List[str] = list(headers_hint) if (headers_hint and scan_start > 0) else []
    page_rows: List[List[Dict[str, Any]]] = []
    checkpoints: List[Dict[str, Any]] = []
    truncated = False
    has_more = False
    reached_eof = False
    record_too_large = False
    scanned = 0

    in_quotes = False
    saw_quote_in_quoted = False
    pending_cr = False
    pending_cp_rec: Optional[int] = None
    last_completed_rec = rec_no
    last_completed_off = scan_start
    cur_field = bytearray()
    cur_record: List[str] = []
    cur_record_bytes = 0
    abs_pos = scan_start
    stripped_bom = scan_start > 0

    def _record_checkpoint(r_no: int, next_byte_off: int) -> None:
        nonlocal last_completed_rec, last_completed_off
        if next_byte_off > last_completed_off and r_no >= last_completed_rec:
            last_completed_rec = r_no
            last_completed_off = next_byte_off
        if r_no > 0 and r_no % 1000 == 0:
            if not checkpoints or checkpoints[-1]['record_number'] != r_no:
                checkpoints.append({'record_number': r_no, 'next_record_byte_offset': next_byte_off})

    def _finish_record(next_byte_off: int, *, defer_checkpoint: bool = False) -> bool:
        nonlocal cur_record_bytes, pending_cp_rec, truncated
        if len(cur_record) < HARD_MAX_SHEET_COLS:
            cur_record.append(cur_field.decode('utf-8', errors='replace'))
        else:
            truncated = True
        cur_field.clear()
        keep_going = _emit_record(next_byte_off, defer_checkpoint=defer_checkpoint)
        cur_record.clear()
        cur_record_bytes = 0
        if defer_checkpoint:
            pending_cp_rec = rec_no
        return keep_going

    def _emit_record(next_byte_off: int, *, defer_checkpoint: bool = False) -> bool:
        nonlocal rec_no, headers, has_more, truncated
        if rec_no == 0 and not headers:
            headers = [f or f'col_{i + 1}' for i, f in enumerate(cur_record[:HARD_MAX_SHEET_COLS])]
        else:
            data_idx = rec_no - 1
            if data_idx >= safe_offset:
                if len(page_rows) < safe_limit:
                    col_n = max(len(headers), min(len(cur_record), HARD_MAX_SHEET_COLS))
                    while len(headers) < col_n:
                        headers.append(f'col_{len(headers) + 1}')
                    page_rows.append([
                        _infer_typed_cell(cur_record[c] if c < len(cur_record) else '')
                        for c in range(col_n)
                    ])
                else:
                    has_more = True
                    return False
        rec_no += 1
        if not defer_checkpoint:
            _record_checkpoint(rec_no, next_byte_off)
        return True

    stop = False
    scan_end = min(safe_total, scan_start + safe_scan)
    for chunk in iter_chunks_fn(scan_start, scan_end - 1):
        if time.monotonic() >= deadline:
            truncated = True
            has_more = True
            break
        if not stripped_bom and chunk.startswith(b'\xef\xbb\xbf'):
            chunk = chunk[3:]
            abs_pos += 3
        stripped_bom = True
        scanned += len(chunk)
        i = 0
        n = len(chunk)
        while i < n:
            if (
                not pending_cr
                and not in_quotes
                and cur_record_bytes == 0
                and rec_no > 0
                and headers
                and (rec_no - 1) < safe_offset
            ):
                # Fast-path unquoted single-line record skip (exact RFC 4180 + cap + checkpoint parity)
                while i < n and (rec_no - 1) < safe_offset:
                    m = _CSV_FAST_SKIP_SPECIAL_RE.search(chunk, i)
                    if m is None:
                        break
                    pos = m.start()
                    ch = chunk[pos]
                    rec_len = pos - i
                    if (
                        ch == 34
                        or rec_len >= MAX_CSV_FIELD_BYTES
                        or (rec_len + 1) > MAX_CSV_RECORD_BYTES
                        or chunk.count(delim_b, i, pos) >= HARD_MAX_SHEET_COLS
                    ):
                        break
                    if ch == 13:
                        if pos + 1 < n and chunk[pos + 1] == 10:
                            rec_no += 1
                            _record_checkpoint(rec_no, abs_pos + pos + 2)
                            i = pos + 2
                            continue
                        if pos + 1 >= n:
                            rec_no += 1
                            pending_cr = True
                            pending_cp_rec = rec_no
                            i = pos + 1
                            break
                        rec_no += 1
                        _record_checkpoint(rec_no, abs_pos + pos + 1)
                        i = pos + 1
                        continue
                    rec_no += 1
                    _record_checkpoint(rec_no, abs_pos + pos + 1)
                    i = pos + 1
                if i >= n:
                    break
            b = chunk[i]
            if pending_cr:
                pending_cr = False
                if b == 10:  # CRLF split across chunk boundary: advance checkpoint past LF
                    if pending_cp_rec is not None:
                        _record_checkpoint(pending_cp_rec, abs_pos + i + 1)
                        pending_cp_rec = None
                    i += 1
                    continue
                if pending_cp_rec is not None:
                    _record_checkpoint(pending_cp_rec, abs_pos + i)
                    pending_cp_rec = None
            cur_record_bytes += 1
            if cur_record_bytes > MAX_CSV_RECORD_BYTES:
                record_too_large = True
                truncated = True
                stop = True
                break
            if in_quotes:
                if saw_quote_in_quoted:
                    if b == 34:  # escaped quote ""
                        if len(cur_field) < MAX_CSV_FIELD_BYTES:
                            cur_field.append(34)
                        else:
                            truncated = True
                        saw_quote_in_quoted = False
                        i += 1
                        continue
                    in_quotes = False
                    saw_quote_in_quoted = False
                    # Fall through to handle delimiter / newline
                elif b == 34:
                    saw_quote_in_quoted = True
                    i += 1
                    continue
                else:
                    if len(cur_field) < MAX_CSV_FIELD_BYTES:
                        cur_field.append(b)
                    else:
                        truncated = True
                    i += 1
                    continue
            if b == 34 and not cur_field:
                in_quotes = True
                i += 1
                continue
            if b == delim_b:
                if len(cur_record) < HARD_MAX_SHEET_COLS:
                    cur_record.append(cur_field.decode('utf-8', errors='replace'))
                else:
                    truncated = True
                cur_field.clear()
                i += 1
                continue
            if b == 13:  # CR or CRLF ends logical record (RFC 4180 + classic CR)
                if i + 1 < n and chunk[i + 1] == 10:
                    next_off = abs_pos + i + 2
                    if not _finish_record(next_off, defer_checkpoint=False):
                        stop = True
                        break
                    i += 2
                    continue
                # CR at end of chunk (or standalone CR followed by next byte in same chunk):
                # defer checkpoint offset until next byte clarifies CR vs CRLF!
                is_chunk_end = (i + 1 >= n)
                next_off = abs_pos + i + 1
                if not _finish_record(next_off, defer_checkpoint=is_chunk_end):
                    stop = True
                    break
                if is_chunk_end:
                    pending_cr = True
                i += 1
                continue
            if b == 10:  # LF ends complete logical record
                next_off = abs_pos + i + 1
                if not _finish_record(next_off, defer_checkpoint=False):
                    stop = True
                    break
                i += 1
                continue
            if len(cur_field) < MAX_CSV_FIELD_BYTES:
                cur_field.append(b)
            else:
                truncated = True
            i += 1
        abs_pos += n
        if stop:
            break

    if pending_cr and pending_cp_rec is not None and abs_pos >= safe_total:
        _record_checkpoint(pending_cp_rec, safe_total)
        pending_cp_rec = None

    if not stop and abs_pos >= safe_total:
        reached_eof = True
        # Emit trailing unterminated record including empty quoted record like `""` (cur_record_bytes > 0)
        if cur_field or cur_record or cur_record_bytes > 0:
            if len(cur_record) < HARD_MAX_SHEET_COLS:
                cur_record.append(cur_field.decode('utf-8', errors='replace'))
            _emit_record(safe_total, defer_checkpoint=False)
    elif not stop:
        has_more = True
        truncated = True

    # Always emit a trailing checkpoint for the last completed record so deep jumps advance monotonically
    if last_completed_rec > 0 and last_completed_off > scan_start and last_completed_off < safe_total:
        if not checkpoints or checkpoints[-1]['record_number'] != last_completed_rec:
            checkpoints.append({'record_number': last_completed_rec, 'next_record_byte_offset': last_completed_off})

    data_rows_seen = max(0, rec_no - 1) if (reached_eof and not has_more) else max(safe_offset + len(page_rows), max(0, rec_no - 1))
    return {
        'sheet_name': 'Sheet1',
        'headers': headers,
        'rows': page_rows,
        'total_rows': data_rows_seen,
        'total_rows_exact': reached_eof and not has_more and not record_too_large and not truncated,
        'has_more': has_more,
        'offset': safe_offset,
        'next_offset': safe_offset + len(page_rows),
        'limit': safe_limit,
        'truncated': truncated or has_more,
        'record_too_large': record_too_large,
        'has_formulas': False,
        'checkpoints': checkpoints,
        'scanned_bytes': scanned,
    }


def _validate_json_depth(val: Any, depth: int) -> None:
    if depth > MAX_JSON_DEPTH:
        raise ValueError('json-depth-exceeded')
    if isinstance(val, dict):
        for v in val.values():
            _validate_json_depth(v, depth + 1)
    elif isinstance(val, list):
        for item in val:
            _validate_json_depth(item, depth + 1)


# ── Typed Tabular Parsers (CSV / TSV / XLSX / ODS) ───────────────────────────

def _infer_typed_cell(raw: Optional[str]) -> Dict[str, Any]:
    if raw is None or raw == '':
        return {'type': 'null', 'value': None, 'display': ''}
    s = str(raw)
    low = s.strip().lower()
    if low in ('true', 'false'):
        return {'type': 'boolean', 'value': low == 'true', 'display': s}
    if s.startswith('#') and low in ('#ref!', '#div/0!', '#value!', '#name?', '#n/a', '#num!'):
        return {'type': 'error', 'value': s, 'display': s}
    if re.fullmatch(r'-?\d+(?:\.\d+)?', s.strip()):
        try:
            num = int(s.strip()) if '.' not in s else float(s.strip())
            return {'type': 'number', 'value': num, 'display': s}
        except ValueError:
            pass
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?', s.strip()):
        return {'type': 'date', 'value': s.strip(), 'display': s}
    return {'type': 'string', 'value': s, 'display': s}


def parse_delimited_table(
    text: str,
    *,
    delimiter: str = ',',
    offset: int = 0,
    limit: int = MAX_CSV_ROWS_PAGE,
) -> Dict[str, Any]:
    """Parse CSV/TSV with typed values, pagination, and truncation markers."""
    cleaned = text[1:] if text.startswith('\ufeff') else text
    reader = csv.reader(io.StringIO(cleaned), delimiter=delimiter)
    rows_raw: List[List[str]] = []
    truncated = False
    for idx, row in enumerate(reader):
        if idx > HARD_MAX_SHEET_ROWS:
            truncated = True
            break
        rows_raw.append(row[:HARD_MAX_SHEET_COLS])

    if not rows_raw:
        return {
            'sheet_name': 'Sheet1',
            'headers': [],
            'rows': [],
            'total_rows': 0,
            'offset': 0,
            'limit': limit,
            'truncated': False,
            'has_formulas': False,
        }
    headers = rows_raw[0]
    body = rows_raw[1:]
    col_count = max(len(headers), max((len(r) for r in body), default=0))
    headers = headers + [f'col_{i + 1}' for i in range(len(headers), col_count)]
    page_slice = body[offset:offset + limit]
    typed_rows = [
        [_infer_typed_cell(r[c] if c < len(r) else '') for c in range(col_count)]
        for r in page_slice
    ]
    return {
        'sheet_name': 'Sheet1',
        'headers': headers,
        'rows': typed_rows,
        'total_rows': len(body),
        'offset': offset,
        'limit': limit,
        'truncated': truncated or (offset + len(typed_rows) < len(body)),
        'has_formulas': False,
    }


def _safe_xml_from_zip(zf: SafeZipArchive, member: str) -> ET.Element:
    raw = zf.read_member(member, max_member_bytes=DEFAULT_ARCHIVE_BUDGET.max_member_read_bytes)
    try:
        return parse_xml_strict(raw, member, max_bytes=DEFAULT_ARCHIVE_BUDGET.max_member_read_bytes)
    except SafeXmlError as exc:
        raise ValueError('office-unsafe-xml') from exc


def _excel_col_index(cell_ref: str) -> Optional[int]:
    m = re.match(r'^([A-Za-z]+)', str(cell_ref or '').strip())
    if not m:
        return None
    idx = 0
    for ch in m.group(1).upper():
        idx = idx * 26 + (ord(ch) - ord('A') + 1)
    return idx - 1


def parse_xlsx_workbook(data: bytes, *, max_rows_per_sheet: int = MAX_CSV_ROWS_PAGE) -> Dict[str, Any]:
    """Pure-stdlib XLSX multi-sheet parser (no formula execution, no external links)."""
    _, _, err = inspect_zip_office(data)
    if err is not None:
        raise ValueError(err)

    with SafeZipArchive(
        data,
        limits=ArchiveLimits(
            max_members=MAX_ZIP_MEMBERS,
            max_total_uncompressed_bytes=MAX_ZIP_UNCOMPRESSED_BYTES,
            max_member_uncompressed_bytes=DEFAULT_ARCHIVE_BUDGET.max_member_read_bytes,
            max_compression_ratio=MAX_ZIP_COMPRESSION_RATIO,
        ),
    ) as zf:
        names = set(zf.namelist())
        rels = _safe_xml_from_zip(zf, 'xl/_rels/workbook.xml.rels')
        targets: Dict[str, str] = {}
        for rel in rels:
            if rel.get('TargetMode', 'Internal') != 'Internal':
                raise ValueError('office-external-relationship-rejected')
            target = posixpath.normpath(posixpath.join('xl', rel.get('Target', ''))).lstrip('/')
            if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', target) and target in names:
                targets[rel.get('Id', '')] = target

        shared_strings: List[str] = []
        if 'xl/sharedStrings.xml' in names:
            ss_root = _safe_xml_from_zip(zf, 'xl/sharedStrings.xml')
            for si in ss_root.findall('{*}si'):
                shared_strings.append(''.join(t.text or '' for t in si.findall('.//{*}t')))

        wb_root = _safe_xml_from_zip(zf, 'xl/workbook.xml')
        sheets_out: List[Dict[str, Any]] = []
        for idx, s_node in enumerate(wb_root.findall('./{*}sheets/{*}sheet')[:HARD_MAX_SHEETS]):
            s_name = s_node.get('name') or f'Sheet{idx + 1}'
            rid = next((v for k, v in s_node.attrib.items() if k.endswith('}id')), '')
            target = targets.get(rid)
            if not target:
                continue
            s_root = _safe_xml_from_zip(zf, target)
            has_formulas = False
            raw_rows: List[List[Dict[str, Any]]] = []
            truncated = False
            for r_idx, row_el in enumerate(s_root.findall('.//{*}sheetData/{*}row')):
                if r_idx >= max_rows_per_sheet + 1:
                    truncated = True
                    break
                row_cells: List[Dict[str, Any]] = []
                for c_idx, c_el in enumerate(row_el.findall('{*}c')):
                    coord_col = _excel_col_index(c_el.get('r', ''))
                    col_pos = coord_col if coord_col is not None else c_idx
                    if col_pos >= HARD_MAX_SHEET_COLS:
                        truncated = True
                        break
                    while len(row_cells) < col_pos:
                        row_cells.append({'type': 'null', 'value': None, 'display': ''})
                    c_type = c_el.get('t', '')
                    if c_el.find('{*}f') is not None:
                        has_formulas = True
                    v_text = c_el.findtext('{*}v')
                    if c_type == 's' and v_text is not None:
                        try:
                            s_val = shared_strings[int(v_text)]
                            cell_val = {'type': 'string', 'value': s_val, 'display': s_val}
                        except (ValueError, IndexError):
                            cell_val = {'type': 'error', 'value': '#REF!', 'display': '#REF!'}
                    elif c_type == 'inlineStr':
                        s_val = ''.join(t.text or '' for t in c_el.findall('.//{*}t'))
                        cell_val = {'type': 'string', 'value': s_val, 'display': s_val}
                    elif c_type == 'b':
                        b_val = v_text == '1'
                        cell_val = {'type': 'boolean', 'value': b_val, 'display': 'TRUE' if b_val else 'FALSE'}
                    elif c_type == 'e':
                        e_val = v_text or '#ERROR!'
                        cell_val = {'type': 'error', 'value': e_val, 'display': e_val}
                    elif v_text is None:
                        cell_val = {'type': 'null', 'value': None, 'display': ''}
                    else:
                        cell_val = _infer_typed_cell(v_text)
                    row_cells.append(cell_val)
                raw_rows.append(row_cells)

            col_count = max((len(r) for r in raw_rows), default=0)
            headers = [
                (raw_rows[0][c]['display'] or f'Col {c + 1}') if raw_rows and c < len(raw_rows[0]) else f'Col {c + 1}'
                for c in range(col_count)
            ]
            body_rows = raw_rows[1:] if len(raw_rows) > 1 else []
            for r in body_rows:
                while len(r) < col_count:
                    r.append({'type': 'null', 'value': None, 'display': ''})
            sheets_out.append({
                'sheet_name': s_name,
                'headers': headers,
                'rows': body_rows,
                'total_rows': len(body_rows),
                'offset': 0,
                'limit': max_rows_per_sheet,
                'truncated': truncated,
                'has_formulas': has_formulas,
            })

    return {'sheets': sheets_out, 'sheet_names': [s['sheet_name'] for s in sheets_out]}


def parse_ods_workbook(data: bytes, *, max_rows_per_sheet: int = MAX_CSV_ROWS_PAGE) -> Dict[str, Any]:
    """Pure-stdlib ODS multi-sheet parser (no formula evaluation, no external links)."""
    _, _, err = inspect_zip_office(data)
    if err is not None:
        raise ValueError(err)

    with SafeZipArchive(
        data,
        limits=ArchiveLimits(
            max_members=MAX_ZIP_MEMBERS,
            max_total_uncompressed_bytes=MAX_ZIP_UNCOMPRESSED_BYTES,
            max_member_uncompressed_bytes=DEFAULT_ARCHIVE_BUDGET.max_member_read_bytes,
            max_compression_ratio=MAX_ZIP_COMPRESSION_RATIO,
        ),
    ) as zf:
        if 'content.xml' not in zf.namelist():
            raise ValueError('ods-missing-content-xml')
        root = _safe_xml_from_zip(zf, 'content.xml')
        sheets_out: List[Dict[str, Any]] = []
        for idx, table in enumerate(root.findall('.//{*}table')[:HARD_MAX_SHEETS]):
            s_name = next((v for k, v in table.attrib.items() if k.endswith('}name')), f'Sheet{idx + 1}')
            raw_rows: List[List[Dict[str, Any]]] = []
            truncated = False
            has_formulas = False
            for r_idx, row_el in enumerate(table.findall('{*}table-row')):
                if r_idx >= max_rows_per_sheet + 1:
                    truncated = True
                    break
                row_cells: List[Dict[str, Any]] = []
                for cell in row_el.findall('{*}table-cell'):
                    repeat = int(next((v for k, v in cell.attrib.items() if k.endswith('}number-columns-repeated')), '1'))
                    repeat = min(repeat, 32)
                    if any(k.endswith('}formula') for k in cell.attrib):
                        has_formulas = True
                    val_type = next((v for k, v in cell.attrib.items() if k.endswith('}value-type')), '')
                    text_val = ''.join(p.text or '' for p in cell.findall('.//{*}p')).strip()
                    if val_type == 'float':
                        raw_v = next((v for k, v in cell.attrib.items() if k.endswith('}value')), text_val)
                        cell_obj = _infer_typed_cell(raw_v)
                    elif val_type == 'boolean':
                        raw_v = next((v for k, v in cell.attrib.items() if k.endswith('}boolean-value')), text_val)
                        cell_obj = _infer_typed_cell(raw_v)
                    elif val_type == 'date':
                        raw_v = next((v for k, v in cell.attrib.items() if k.endswith('}date-value')), text_val)
                        cell_obj = {'type': 'date', 'value': raw_v, 'display': text_val or raw_v}
                    elif not text_val:
                        cell_obj = {'type': 'null', 'value': None, 'display': ''}
                    else:
                        cell_obj = {'type': 'string', 'value': text_val, 'display': text_val}
                    for _ in range(repeat):
                        if len(row_cells) >= HARD_MAX_SHEET_COLS:
                            truncated = True
                            break
                        row_cells.append(cell_obj)
                if any(c['type'] != 'null' for c in row_cells):
                    raw_rows.append(row_cells)
            col_count = max((len(r) for r in raw_rows), default=0)
            headers = [
                (raw_rows[0][c]['display'] or f'Col {c + 1}') if raw_rows and c < len(raw_rows[0]) else f'Col {c + 1}'
                for c in range(col_count)
            ]
            body_rows = raw_rows[1:] if len(raw_rows) > 1 else []
            for r in body_rows:
                while len(r) < col_count:
                    r.append({'type': 'null', 'value': None, 'display': ''})
            sheets_out.append({
                'sheet_name': s_name,
                'headers': headers,
                'rows': body_rows,
                'total_rows': len(body_rows),
                'offset': 0,
                'limit': max_rows_per_sheet,
                'truncated': truncated,
                'has_formulas': has_formulas,
            })

    return {'sheets': sheets_out, 'sheet_names': [s['sheet_name'] for s in sheets_out]}


# ── Office Document / Presentation Text & Outline Extraction ─────────────────

def extract_office_document_pages(data: bytes, fmt: str, *, max_pages: int = HARD_MAX_PAGES) -> Dict[str, Any]:
    """Pure-stdlib bounded text & outline extractor for DOCX, PPTX, ODT, ODP."""
    _, _, err = inspect_zip_office(data)
    if err is not None:
        raise ValueError(err)

    outline: List[Dict[str, Any]] = []
    pages: List[Dict[str, Any]] = []
    total_chars = 0

    with SafeZipArchive(
        data,
        limits=ArchiveLimits(
            max_members=MAX_ZIP_MEMBERS,
            max_total_uncompressed_bytes=MAX_ZIP_UNCOMPRESSED_BYTES,
            max_member_uncompressed_bytes=DEFAULT_ARCHIVE_BUDGET.max_member_read_bytes,
            max_compression_ratio=MAX_ZIP_COMPRESSION_RATIO,
        ),
    ) as zf:
        names = set(zf.namelist())
        if fmt == 'docx':
            doc = _safe_xml_from_zip(zf, 'word/document.xml')
            paragraphs: List[str] = []
            for p in doc.findall('.//{*}p'):
                txt = ''.join(t.text or '' for t in p.findall('.//{*}t')).strip()
                if not txt:
                    continue
                style_el = p.find('.//{*}pStyle')
                style_val = next((v for k, v in (style_el.attrib.items() if style_el is not None else ()) if k.endswith('}val')), '')
                if style_val.lower().startswith('heading') and len(outline) < MAX_OFFICE_OUTLINE_ITEMS:
                    outline.append({'title': txt[:120], 'level': 1, 'page': 1})
                paragraphs.append(txt)
                total_chars += len(txt)
                if total_chars > MAX_OFFICE_TEXT_BYTES:
                    break
            pages.append({'page': 1, 'title': 'Document', 'text': '\n\n'.join(paragraphs)})
        elif fmt == 'pptx':
            ordered_slide_targets: List[str] = []
            if 'ppt/_rels/presentation.xml.rels' in names and 'ppt/presentation.xml' in names:
                rels = _safe_xml_from_zip(zf, 'ppt/_rels/presentation.xml.rels')
                targets: Dict[str, str] = {}
                for rel in rels:
                    if rel.get('TargetMode', 'Internal') != 'Internal':
                        raise ValueError('office-external-relationship-rejected')
                    target = posixpath.normpath(posixpath.join('ppt', rel.get('Target', ''))).lstrip('/')
                    if re.fullmatch(r'ppt/slides/slide\d+\.xml', target) and target in names:
                        targets[rel.get('Id', '')] = target
                pres = _safe_xml_from_zip(zf, 'ppt/presentation.xml')
                for sld in pres.findall('./{*}sldIdLst/{*}sldId')[:max_pages]:
                    rid = next((v for k, v in sld.attrib.items() if k.endswith('}id')), '')
                    target = targets.get(rid)
                    if target:
                        ordered_slide_targets.append(target)
            if not ordered_slide_targets:
                raw_slides = [n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)]
                raw_slides.sort(key=lambda n: int(re.search(r'(\d+)\.xml\Z', n).group(1)))  # type: ignore[union-attr]
                ordered_slide_targets = raw_slides[:max_pages]

            _DECORATIVE_PH_TYPES = frozenset(('sldnum', 'ftr', 'dt', 'hdr'))
            _TITLE_PH_TYPES = frozenset(('title', 'ctrtitle'))
            _NUMERIC_ONLY_RE = re.compile(r'^\s*\d{1,4}\s*(?:/\s*\d{1,4})?\s*\Z')

            for idx, target in enumerate(ordered_slide_targets, 1):
                s_root = _safe_xml_from_zip(zf, target)
                title_candidates: List[str] = []
                body_lines: List[str] = []
                shapes = s_root.findall('.//{*}sp')
                for sp in shapes:
                    ph = sp.find('.//{*}nvSpPr/{*}nvPr/{*}ph')
                    ph_type = (ph.get('type') or '').strip().lower() if ph is not None else ''
                    if ph_type in _DECORATIVE_PH_TYPES:
                        continue
                    sp_lines = [
                        ''.join(t.text or '' for t in p.findall('.//{*}t')).strip()
                        for p in sp.findall('.//{*}p')
                    ]
                    sp_lines = [ln for ln in sp_lines if ln]
                    if not sp_lines:
                        continue
                    if ph_type in _TITLE_PH_TYPES:
                        title_candidates.extend(sp_lines)
                    body_lines.extend(sp_lines)

                # Fallback ONLY when the slide has zero <p:sp> shapes (e.g., table-only or raw paragraph slides),
                # never re-introducing skipped decorative placeholders (`sldNum`, `ftr`, `dt`, `hdr`).
                if not body_lines and not shapes:
                    body_lines = [
                        ''.join(t.text or '' for t in p.findall('.//{*}t')).strip()
                        for p in s_root.findall('.//{*}p')
                    ]
                    body_lines = [ln for ln in body_lines if ln]

                # Prefer explicit OOXML title/ctrTitle placeholder; otherwise first non-decorative line
                picked_title = ''
                for cand in title_candidates:
                    if cand:
                        picked_title = cand
                        break
                if not picked_title:
                    for cand in body_lines:
                        if cand and not _NUMERIC_ONLY_RE.fullmatch(cand):
                            picked_title = cand
                            break
                title = (picked_title or f'Slide {idx}')[:120]

                # Extract optional speaker notes via internal slide rels
                notes_text = ''
                slide_base = posixpath.basename(target)
                slide_rels_path = f'ppt/slides/_rels/{slide_base}.rels'
                if slide_rels_path in names:
                    try:
                        s_rels = _safe_xml_from_zip(zf, slide_rels_path)
                        for srel in s_rels:
                            if srel.get('TargetMode', 'Internal') != 'Internal':
                                continue
                            nt = posixpath.normpath(posixpath.join('ppt/slides', srel.get('Target', ''))).lstrip('/')
                            if re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml', nt) and nt in names:
                                n_root = _safe_xml_from_zip(zf, nt)
                                n_lines = []
                                for nsp in n_root.findall('.//{*}sp'):
                                    nph = nsp.find('.//{*}nvSpPr/{*}nvPr/{*}ph')
                                    nph_type = (nph.get('type') or '').strip().lower() if nph is not None else ''
                                    if nph_type in _DECORATIVE_PH_TYPES:
                                        continue
                                    for np in nsp.findall('.//{*}p'):
                                        ntxt = ''.join(t.text or '' for t in np.findall('.//{*}t')).strip()
                                        if ntxt and not _NUMERIC_ONLY_RE.fullmatch(ntxt):
                                            n_lines.append(ntxt)
                                notes_text = '\n'.join(n_lines)[:4000]
                                break
                    except Exception:
                        notes_text = ''

                outline.append({'title': title, 'level': 1, 'page': idx})
                page_entry: Dict[str, Any] = {'page': idx, 'title': title, 'text': '\n'.join(body_lines)}
                if notes_text:
                    page_entry['notes'] = notes_text
                pages.append(page_entry)
        elif fmt in ('odt', 'odp'):
            if 'content.xml' not in names:
                raise ValueError('odf-missing-content-xml')
            root = _safe_xml_from_zip(zf, 'content.xml')
            if fmt == 'odp':
                draw_pages = root.findall('.//{*}page')[:max_pages]
                for idx, pg in enumerate(draw_pages, 1):
                    lines = [''.join(p.itertext()).strip() for p in pg.findall('.//{*}p')]
                    lines = [ln for ln in lines if ln]
                    title = lines[0][:120] if lines else f'Slide {idx}'
                    outline.append({'title': title, 'level': 1, 'page': idx})
                    pages.append({'page': idx, 'title': title, 'text': '\n'.join(lines)})
            else:
                paragraphs = [''.join(p.itertext()).strip() for p in root.findall('.//{*}p')]
                paragraphs = [p for p in paragraphs if p]
                for h in root.findall('.//{*}h')[:MAX_OFFICE_OUTLINE_ITEMS]:
                    ht = ''.join(h.itertext()).strip()
                    if ht:
                        outline.append({'title': ht[:120], 'level': 1, 'page': 1})
                pages.append({'page': 1, 'title': 'Document', 'text': '\n\n'.join(paragraphs)})

    return {
        'pages': pages,
        'page_count': len(pages),
        'outline': outline,
    }


DEFAULT_FORMAT_RULE_REGISTRY: FormatRuleRegistry = build_default_format_rule_registry(
    mime_by_format=MIME_BY_FORMAT,
    extensions_by_format={
        'code': sorted(_CODE_EXTS),
        'text': sorted(_TEXT_EXTS),
        'markdown': sorted(_MARKDOWN_EXTS),
        'html': sorted(_HTML_EXTS),
        'svg': ('svg',),
        'json': sorted(_JSON_EXTS),
        'yaml': sorted(_YAML_EXTS),
        'csv': ('csv',),
        'tsv': ('tsv',),
        'image': sorted(_IMAGE_EXTS),
        'pdf': ('pdf',),
        'video': sorted(_VIDEO_EXTS),
        'audio': sorted(_AUDIO_EXTS),
        'docx': ('docx',),
        'pptx': ('pptx',),
        'xlsx': ('xlsx',),
        'odt': ('odt',),
        'odp': ('odp',),
        'ods': ('ods',),
        'binary': (),
    },
)


def get_format_rule_registry() -> FormatRuleRegistry:
    """Return the contract-whitelist-governed 20-format rule registry."""
    return DEFAULT_FORMAT_RULE_REGISTRY


def default_representation_profile(fmt: str) -> Tuple[str, str, str]:
    """Return `(transport_kind, isolation_tier, edit_mode)` defaults for a detected format."""
    return DEFAULT_FORMAT_RULE_REGISTRY.representation_profile(fmt)
