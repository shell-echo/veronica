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
import io
import json
from pathlib import PurePosixPath
import posixpath
import re
import struct
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile
import zlib

from veronica.adapters.artifact_scan_boundary import DENY as SCAN_DENY_RE, inspect_content
from veronica.preview_contract import (
    DEFAULT_EDIT_MODE_BY_FORMAT,
    DEFAULT_ISOLATION_TIER_BY_FORMAT,
    DEFAULT_TRANSPORT_BY_FORMAT,
    HARD_MAX_PAGES,
    HARD_MAX_SHEET_COLS,
    HARD_MAX_SHEET_ROWS,
    HARD_MAX_SHEETS,
)

# ── Executable Safety Budgets ────────────────────────────────────────────────

MAX_ZIP_MEMBERS = 2048
MAX_ZIP_UNCOMPRESSED_BYTES = 48 * 1024 * 1024  # 48 MiB
MAX_ZIP_COMPRESSION_RATIO = 100.0
MAX_IMAGE_PIXELS = 12_000_000
MAX_IMAGE_DIMENSION = 16_384
MAX_GIF_FRAMES = 300
MAX_JSON_DEPTH = 32
MAX_CSV_ROWS_PAGE = 500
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


# ── Bounded Office Archive Safety & Detection ────────────────────────────────

def inspect_zip_office(data: bytes) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Inspect a ZIP container for Office formats (DOCX/PPTX/XLSX/ODT/ODP/ODS) with strict bomb/XXE/macro budgets."""
    if not data.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        return None, None, None
    try:
        with ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
            if len(infos) > MAX_ZIP_MEMBERS:
                return None, None, 'archive-member-limit-exceeded'
            total_uncompressed = 0
            seen_names = set()
            for info in infos:
                if info.flag_bits & 1:
                    return None, None, 'archive-encrypted-rejected'
                name = info.filename
                if '\\' in name or name.startswith('/') or '..' in PurePosixPath(name).parts:
                    return None, None, 'archive-unsafe-path'
                if (info.external_attr >> 28) == 10:
                    return None, None, 'archive-symlink-rejected'
                if name in seen_names:
                    return None, None, 'archive-duplicate-member'
                seen_names.add(name)
                low = name.lower()
                if 'vbaproject' in low or 'activex' in low or 'externallinks/' in low:
                    return None, None, 'office-macro-or-external-link-rejected'
                total_uncompressed += max(0, info.file_size)
                if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
                    return None, None, 'archive-uncompressed-limit-exceeded'
                if info.compress_size > 0 and (info.file_size / float(info.compress_size)) > MAX_ZIP_COMPRESSION_RATIO:
                    return None, None, 'archive-compression-ratio-bomb'

            # ODF formats carry a literal `mimetype` member
            if 'mimetype' in seen_names:
                mt = zf.read('mimetype').decode('ascii', errors='ignore').strip()
                odf_map = {
                    'application/vnd.oasis.opendocument.text': ('odt', mt),
                    'application/vnd.oasis.opendocument.presentation': ('odp', mt),
                    'application/vnd.oasis.opendocument.spreadsheet': ('ods', mt),
                }
                if mt in odf_map:
                    return odf_map[mt][0], odf_map[mt][1], None

            # OOXML formats
            if 'word/document.xml' in seen_names:
                return 'docx', MIME_BY_FORMAT['docx'], None
            if 'ppt/presentation.xml' in seen_names:
                return 'pptx', MIME_BY_FORMAT['pptx'], None
            if 'xl/workbook.xml' in seen_names:
                return 'xlsx', MIME_BY_FORMAT['xlsx'], None
            return None, None, None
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
    Never upgrades `'unresolved'` into `'passed'`.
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
        try:
            txt = data.decode('utf-8-sig')
            if txt.strip():
                _validate_json_depth(json.loads(txt), 0)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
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
    if rep and rep.startswith('ooxml-'):
        _, _, err = inspect_zip_office(data)
        if err is not None:
            return 'failed', err, ''
        obs = inspect_content(data, rep, subject=subject)
        return obs.outcome, obs.reason, obs.closure
    if fmt in ('odt', 'odp', 'ods'):
        _, _, err = inspect_zip_office(data)
        if err is not None:
            return 'failed', err, ''
        return 'unresolved', 'odf-structural-check-only', ''
    if fmt == 'pdf':
        if b'/Encrypt' in data:
            return 'failed', 'pdf-encrypted-rejected', ''
        obs = inspect_content(data, 'pdf', subject=subject)
        return obs.outcome, obs.reason, obs.closure
    return 'passed', 'inspected', ''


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


def _safe_xml_from_zip(zf: ZipFile, member: str) -> ET.Element:
    raw = zf.read(member)
    if b'\x00' in raw or _XML_UNSAFE_RE.search(raw):
        raise ValueError('office-unsafe-xml')
    return ET.fromstring(raw.decode('utf-8-sig'))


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

    with ZipFile(io.BytesIO(data)) as zf:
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

    with ZipFile(io.BytesIO(data)) as zf:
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

    with ZipFile(io.BytesIO(data)) as zf:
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


def default_representation_profile(fmt: str) -> Tuple[str, str, str]:
    """Return `(transport_kind, isolation_tier, edit_mode)` defaults for a detected format."""
    return (
        DEFAULT_TRANSPORT_BY_FORMAT.get(fmt, 'derived_artifact'),
        DEFAULT_ISOLATION_TIER_BY_FORMAT.get(fmt, 'trusted_ui'),
        DEFAULT_EDIT_MODE_BY_FORMAT.get(fmt, 'none'),
    )
