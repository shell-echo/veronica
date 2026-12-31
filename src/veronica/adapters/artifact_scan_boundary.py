"""Local, conservative content inspection. Unknown regions cannot grant a pass."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from html.parser import HTMLParser
from pathlib import PurePosixPath
import re
import time
import xml.etree.ElementTree as ET
import posixpath
import struct
import zlib
from zipfile import BadZipFile
from veronica.safe_archive import (
    ArchiveLimits,
    SafeArchiveError,
    SafeXmlError,
    SafeZipArchive,
    decode_xml_bytes_strict,
    parse_xml_strict,
)


@dataclass(frozen=True)
class Observation:
    outcome: str
    reason: str
    closure: str
    evidence: str
    digest: str
    length: int
    representation: str
    rules: str
    subject: str
    complete: bool


RULES = 'local-static-inspection-2'
DENY = re.compile(rb'EICAR-STANDARD-ANTIVIRUS-TEST-FILE|-----BEGIN [A-Z ]*PRIVATE KEY-----|'
                  rb'<!(?:ENTITY|DOCTYPE\s+[^>]*SYSTEM)|TargetMode\s*=\s*["\x27]External|'
                  rb'vbaProject|application/vnd.ms-office.activeX', re.I)


PRIVATE = re.compile(rb'(?:AKIA[A-Z0-9]{16}|Bearer [A-Za-z0-9._-]{24,}|-----BEGIN .*?PRIVATE KEY)', re.I)


_PRINTER_SETTINGS_MEMBER_RE = re.compile(r'^ppt/printerSettings/printerSettings[0-9]+\.bin$')
_PRINTER_SETTINGS_CONTENT_TYPE = 'application/vnd.openxmlformats-officedocument.presentationml.printerSettings'
_PRINTER_SETTINGS_REL_TYPE = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/printerSettings'
_APPLE_PLIST_DOCTYPE = (
    '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
    '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
)

_ODF_EXPECTED_MIME = {
    'odf-odt': 'application/vnd.oasis.opendocument.text',
    'odf-odp': 'application/vnd.oasis.opendocument.presentation',
    'odf-ods': 'application/vnd.oasis.opendocument.spreadsheet',
}
_ODF_REQUIRED_MEMBERS = frozenset(('mimetype', 'content.xml', 'META-INF/manifest.xml'))
_ODF_FORBIDDEN_DIR_SEGMENTS = frozenset((
    'basic',
    'scripts',
    'dialogs',
    'configurations2',
    'objectreplacements',
))
_ODF_FORBIDDEN_EXTENSIONS = frozenset((
    '.bin', '.js', '.mjs', '.cjs', '.py', '.bsh', '.vbs', '.vba',
    '.ps1', '.sh', '.bat', '.cmd', '.class', '.jar', '.exe', '.dll',
    '.so', '.dylib', '.swf', '.ocx',
))
_ODF_ENCRYPTED_MANIFEST_TAGS = frozenset((
    'encryption-data',
    'algorithm',
    'key-derivation',
    'start-key-generation',
))
_ODF_FORBIDDEN_XML_TAGS = frozenset((
    'script',
    'scripts',
    'event-listener',
    'event-listeners',
    'applet',
    'plugin',
    'floating-frame',
    'dde-source',
    'dde-connection',
    'dde-connection-decl',
    'dde-connection-decls',
    'dde-link',
    'dde-links',
    'connection-resource',
    'data-source',
    'database-source-sql',
    'database-source-query',
    'database-source-table',
    'cell-range-source',
    'file-based-database',
    'server-database',
    'table-source',
    'sheet-source',
    'section-source',
    'binary-data',
    'object',
    'object-ole',
    'library-embedded',
    'library-linked',
    'libraries',
))
_ODF_SCRIPT_LIBRARY_NS_PREFIXES = (
    '{http://openoffice.org/2000/script}',
    '{http://openoffice.org/2000/library}',
    '{urn:oasis:names:tc:opendocument:xmlns:script:',
)
_XML_BASE_ATTR = '{http://www.w3.org/XML/1998/namespace}base'
_ODF_DANGEROUS_HREF_SCHEMES = (
    'javascript:',
    'vbscript:',
    'file:',
    'data:',
    'macro:',
    'vnd.sun.star.script:',
    'vnd.sun.star.expand:',
    'vnd.sun.star.command:',
)
_ODF_DANGEROUS_MANIFEST_MIMES = frozenset((
    'application/javascript',
    'text/javascript',
    'application/ecmascript',
    'text/ecmascript',
    'application/x-shockwave-flash',
    'application/vnd.sun.star.oleobject',
))
_XML_STYLESHEET_PI_RE = re.compile(rb'<\?xml-stylesheet\b', re.I)


def _odf_has_forbidden_path(filename: str, *, is_dir: bool) -> bool:
    parts = tuple(seg.lower() for seg in PurePosixPath(filename).parts if seg not in ('', '.'))
    if not parts:
        return True
    dir_segments = parts if is_dir else parts[:-1]
    if any(seg in _ODF_FORBIDDEN_DIR_SEGMENTS or seg.startswith('object') for seg in dir_segments):
        return True
    if not is_dir:
        if '/'.join(parts) == 'meta-inf/macrosignatures.xml':
            return True
        if PurePosixPath(filename).suffix.lower() in _ODF_FORBIDDEN_EXTENSIONS:
            return True
    return False


def _strip_jpeg_zero_padding(data: bytes, *, allow_standard_meta: bool) -> bytes:
    """Allow at most 2 trailing NUL pad bytes after JPEG EOI (used by python-docx default thumbnail)."""
    if allow_standard_meta and len(data) >= 34 and data[-1] == 0:
        trimmed = data.rstrip(b'\x00')
        if len(data) - len(trimmed) <= 2 and trimmed.endswith(b'\xff\xd9'):
            return trimmed
    return data


def _valid_jpeg_stdlib(data, *, allow_standard_meta=False):
    """Strict pure-stdlib JPEG validator for zero-dependency runtimes without Pillow."""
    data = _strip_jpeg_zero_padding(data, allow_standard_meta=allow_standard_meta)
    if len(data) < 32 or not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'):
        return False
    if data.find(b'\xff\xd9') != len(data) - 2:
        return False
    pos = 2
    n = len(data)
    saw_sof = False
    meta_bytes = 0
    while pos < n - 2:
        if data[pos] != 0xFF:
            return False
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n - 1:
            return False
        marker = data[pos]
        pos += 1
        if marker in (0x00, 0xD8, 0xD9):
            return False
        if pos + 2 > n:
            return False
        seg_len = int.from_bytes(data[pos:pos + 2], 'big')
        if seg_len < 2 or pos + seg_len > n - 2:
            return False
        payload = data[pos + 2:pos + seg_len]
        if marker == 0xE0:
            if not payload.startswith(b'JFIF\0') or len(payload) != 14:
                return False
        elif allow_standard_meta and marker == 0xE1 and payload.startswith((b'Exif\0\0MM\0*', b'Exif\0\0II*\0')):
            meta_bytes += len(payload)
            if meta_bytes > 8192 or DENY.search(payload) or PRIVATE.search(payload):
                return False
        elif allow_standard_meta and marker == 0xE2 and payload.startswith(b'ICC_PROFILE\0'):
            meta_bytes += len(payload)
            if meta_bytes > 8192 or DENY.search(payload) or PRIVATE.search(payload):
                return False
        elif marker in (0xC0, 0xC1, 0xC2):
            if seg_len < 8 or payload[0] != 8:
                return False
            height = int.from_bytes(payload[1:3], 'big')
            width = int.from_bytes(payload[3:5], 'big')
            comps = payload[5]
            if (
                not width or not height
                or width * height > 12_000_000
                or max(width, height) > 32768
                or comps not in (1, 3)
                or seg_len != 8 + 3 * comps
            ):
                return False
            saw_sof = True
        elif marker == 0xDD:
            if seg_len != 4:
                return False
        elif marker in (0xDB, 0xC4):
            pass
        elif marker == 0xDA:
            if not saw_sof or seg_len < 6:
                return False
            ns = payload[0]
            if ns not in (1, 3) or seg_len != 6 + 2 * ns:
                return False
            return pos + seg_len < n - 2
        else:
            # Reject unexpected APP1..APP15, COM, or unknown marker payloads conservatively.
            return False
        pos += seg_len
    return False


def _valid_ooxml_printer_settings(raw, member_name, declared_printer_parts, referenced_printer_parts):
    """Validate exact macOS PrintSettingsTicket plist blobs bundled by python-pptx default.pptx."""
    if not _PRINTER_SETTINGS_MEMBER_RE.fullmatch(member_name):
        return False
    if len(raw) == 0 or len(raw) > 65536:
        return False
    if member_name not in referenced_printer_parts:
        return False
    if 'default:bin' not in declared_printer_parts and member_name not in declared_printer_parts:
        return False
    if DENY.search(raw) or PRIVATE.search(raw):
        return False
    offset = 0
    chunks = 0
    while offset < len(raw):
        if chunks == 0:
            if offset + 12 > len(raw):
                return False
            ver, _idx, chunk_len = struct.unpack_from('<3I', raw, offset)
            offset += 12
        else:
            if offset + 8 > len(raw):
                return False
            ver, chunk_len = struct.unpack_from('<2I', raw, offset)
            offset += 8
        if ver != 2 or chunk_len <= 0 or offset + chunk_len > len(raw):
            return False
        chunk = raw[offset:offset + chunk_len]
        offset += chunk_len
        chunks += 1
        try:
            text = chunk.decode('utf-8')
        except UnicodeDecodeError:
            return False
        if not text.lstrip().startswith('<?xml') or '\x00' in text:
            return False
        if re.search(r'<!ENTITY|SYSTEM\b|<!\[CDATA\[', text, re.I):
            return False
        if '<!DOCTYPE' in text:
            if text.count('<!DOCTYPE') != 1 or _APPLE_PLIST_DOCTYPE not in text:
                return False
            sanitized = text.replace(_APPLE_PLIST_DOCTYPE, '', 1)
        else:
            sanitized = text
        try:
            root = ET.fromstring(sanitized)
        except ET.ParseError:
            return False
        if root.tag != 'plist':
            return False
        # Only passive Apple plist scalar/container tags are allowed.
        for el in root.iter():
            if el.tag not in ('plist', 'dict', 'array', 'key', 'string', 'integer', 'real', 'true', 'false', 'data', 'date'):
                return False
    return chunks >= 1 and offset == len(raw)


def _valid_png_keyword(keyword: bytes) -> bool:
    if not (1 <= len(keyword) <= 79):
        return False
    if keyword[0] == 0x20 or keyword[-1] == 0x20 or b'  ' in keyword:
        return False
    return all((0x20 <= b <= 0x7E) or (0xA1 <= b <= 0xFF) for b in keyword)


def _has_forbidden_unicode_ctrl(text: str, *, allow_ws: bool = False) -> bool:
    for ch in text:
        code = ord(ch)
        if code < 0x20:
            if not (allow_ws and ch in ('\t', '\n', '\r')):
                return True
        elif 0x7F <= code <= 0x9F:
            return True
    return False


def _valid_png_ancillary_meta(tag: bytes, payload: bytes, *, color_type: int, has_idat: bool) -> bool:
    """Validate bounded passive standard PNG metadata chunks for OOXML-embedded media."""
    n = len(payload)
    if not has_idat and (tag, n) in ((b'pHYs', 9), (b'sRGB', 1), (b'gAMA', 4), (b'cHRM', 32)):
        return True
    if not has_idat and tag == b'bKGD':
        expected = 2 if color_type in (0, 4) else 6
        return n == expected
    if tag == b'tIME':
        if n != 7:
            return False
        month, day, hour, minute, second = payload[2], payload[3], payload[4], payload[5], payload[6]
        return 1 <= month <= 12 and 1 <= day <= 31 and hour <= 23 and minute <= 59 and second <= 60
    if tag == b'tEXt':
        sep = payload.find(b'\x00')
        if sep < 1 or sep > 79 or not _valid_png_keyword(payload[:sep]):
            return False
        text_raw = payload[sep + 1:]
        if b'\x00' in text_raw:
            return False
        if not all((0x20 <= b <= 0x7E) or (0xA0 <= b <= 0xFF) or b in (9, 10, 13) for b in text_raw):
            return False
        return not DENY.search(payload) and not PRIVATE.search(payload)
    if tag == b'iTXt':
        sep = payload.find(b'\x00')
        if sep < 1 or sep > 79 or not _valid_png_keyword(payload[:sep]) or sep + 3 > n:
            return False
        comp_flag = payload[sep + 1]
        comp_method = payload[sep + 2]
        if comp_flag not in (0, 1) or comp_method != 0:
            return False
        sep2 = payload.find(b'\x00', sep + 3)
        if sep2 == -1:
            return False
        lang_tag = payload[sep + 3:sep2]
        if len(lang_tag) > 64 or not all(
            (0x41 <= b <= 0x5A) or (0x61 <= b <= 0x7A) or (0x30 <= b <= 0x39) or b == 0x2D
            for b in lang_tag
        ):
            return False
        sep3 = payload.find(b'\x00', sep2 + 1)
        if sep3 == -1:
            return False
        translated_kw = payload[sep2 + 1:sep3]
        if len(translated_kw) > 256 or b'\x00' in translated_kw:
            return False
        try:
            tkw_str = translated_kw.decode('utf-8')
        except UnicodeDecodeError:
            return False
        if _has_forbidden_unicode_ctrl(tkw_str, allow_ws=False):
            return False
        text_raw = payload[sep3 + 1:]
        if comp_flag == 1:
            dec = zlib.decompressobj()
            try:
                text_raw = dec.decompress(text_raw, 8192 + 1)
            except zlib.error:
                return False
            if not dec.eof or dec.unused_data or len(text_raw) > 8192:
                return False
        if b'\x00' in text_raw:
            return False
        try:
            text_str = text_raw.decode('utf-8')
        except UnicodeDecodeError:
            return False
        if _has_forbidden_unicode_ctrl(text_str, allow_ws=True):
            return False
        return (
            not DENY.search(payload)
            and not PRIVATE.search(payload)
            and not DENY.search(translated_kw)
            and not PRIVATE.search(translated_kw)
            and not DENY.search(text_raw)
            and not PRIVATE.search(text_raw)
        )
    return False


def valid_image(data, fmt, *, allow_standard_meta=False):
    """Decode only bounded, inspectable image representations."""
    if fmt == 'jpeg':
        data = _strip_jpeg_zero_padding(data, allow_standard_meta=allow_standard_meta)
        try:
            from PIL import Image
        except ImportError:
            return _valid_jpeg_stdlib(data, allow_standard_meta=allow_standard_meta)
        try:
            with Image.open(BytesIO(data), formats=['JPEG']) as image:
                def _allowed_app(marker, raw):
                    if marker == 'APP0' and raw.startswith(b'JFIF\0') and len(raw) == 14:
                        return True
                    if allow_standard_meta and marker == 'APP1' and len(raw) <= 4096 and raw.startswith((b'Exif\0\0MM\0*', b'Exif\0\0II*\0')):
                        return not DENY.search(raw) and not PRIVATE.search(raw)
                    if allow_standard_meta and marker == 'APP2' and len(raw) <= 4096 and raw.startswith(b'ICC_PROFILE\0'):
                        return not DENY.search(raw) and not PRIVATE.search(raw)
                    return False

                if (image.width * image.height > 12_000_000 or image.mode not in ('RGB', 'L')
                        or any(not _allowed_app(marker, raw) for marker, raw in image.applist)
                        or data.find(b'\xff\xd9') != len(data) - 2):
                    return False
                image.load()
                return True
        except (Image.DecompressionBombError, ValueError, OSError, SyntaxError):
            return False
    if fmt != 'png' or not data.startswith(b'\x89PNG\r\n\x1a\n'):
        return False
    offset = 8
    compressed = bytearray()
    color_type = -1
    meta_bytes = 0
    for i in range(4096):
        if offset + 12 > len(data):
            return False
        n = int.from_bytes(data[offset:offset+4], 'big')
        tag = data[offset+4:offset+8]
        payload = data[offset+8:offset+8+n]
        offset += 12 + n
        if offset > len(data) or zlib.crc32(tag + payload) != int.from_bytes(data[offset-4:offset], 'big'):
            return False
        if i == 0:
            if tag != b'IHDR' or n != 13 or payload[8] != 8 or any(payload[10:]):
                return False
            width, height = int.from_bytes(payload[:4], 'big'), int.from_bytes(payload[4:8], 'big')
            color_type = payload[9]
            channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(color_type)
            if not channels or not width or not height or width * height > 12_000_000 or max(width, height) > 32768:
                return False
            stride = width * channels + 1
        elif tag == b'IDAT':
            compressed.extend(payload)
        elif tag == b'IEND' and n == 0 and offset == len(data):
            if not compressed:
                return False
            decoder = zlib.decompressobj()
            try:
                pixels = decoder.decompress(compressed, stride * height + 1)
            except zlib.error:
                return False
            return (decoder.eof and not decoder.unused_data and len(pixels) == stride * height
                    and max(pixels[::stride]) <= 4 and not PRIVATE.search(pixels) and not DENY.search(pixels))
        elif allow_standard_meta:
            if tag in (b'tEXt', b'iTXt'):
                meta_bytes += n
                if meta_bytes > 8192:
                    return False
            if not _valid_png_ancillary_meta(tag, payload, color_type=color_type, has_idat=bool(compressed)):
                return False
        elif compressed or (tag, n) not in ((b'pHYs', 9), (b'sRGB', 1), (b'gAMA', 4), (b'cHRM', 32)):
            return False
    return False


CSS_REFERENCE = re.compile(
    r"""@import\s+['"]([^'"]+)['"]|url\(\s*['"]?([^'"()\s]+)['"]?\s*\)""", re.I)


class StaticReferences(HTMLParser):
    def __init__(self, *, allow_self_contained_html=False):
        super().__init__()
        self.paths = set()
        self.unsafe = False
        self.in_style = False
        self.allow_self_contained_html = allow_self_contained_html

    def css(self, text):
        work = re.sub(r'/\*.*?\*/', ' ', text, flags=re.S) if self.allow_self_contained_html else text
        if re.search(r'\\|/\*|image-set|expression\s*\(|-moz-binding', work, re.I):
            self.unsafe = True
        for match in CSS_REFERENCE.finditer(work):
            ref = match[1] or match[2]
            if not ref.startswith('#'):
                self.paths.add(ref)
        remaining = CSS_REFERENCE.sub(' asset ', work)
        if re.search(r'url\s*\(|@import(?!\s+asset\s)', remaining, re.I):
            self.unsafe = True

    def handle_pi(self, data):
        if not re.fullmatch(r"""xml\s+version=['"]1\.[01]['"](?:\s+encoding=['"]utf-8['"])?\s*\?""", data, re.I):
            self.unsafe = True

    def handle_data(self, data):
        if self.in_style:
            self.css(data)

    def handle_endtag(self, tag):
        if tag == 'style':
            self.in_style = False

    def handle_starttag(self, tag, attrs):
        if tag == 'style':
            self.in_style = True
        is_inline_script = (
            self.allow_self_contained_html
            and tag == 'script'
            and not any(
                n in {'src', 'href', 'xlink:href', 'integrity', 'crossorigin', 'http-equiv', 'srcdoc'}
                for n, _ in attrs
            )
        )
        if ':' in tag or (
            tag in {'script', 'iframe', 'embed', 'object', 'base', 'form', 'frame', 'portal', 'animate', 'set'}
            and not is_inline_script
        ):
            self.unsafe = True
        for name, value in attrs:
            if ':' in name and name not in {'xlink:href', 'xmlns:xlink', 'xml:lang', 'xml:space'}:
                self.unsafe = True
            if (name.startswith('on') and not self.allow_self_contained_html) or name in {
                'http-equiv', 'srcdoc', 'ping', 'action', 'formaction', 'archive', 'codebase', 'manifest',
            }:
                self.unsafe = True
            if name in {'style', 'fill', 'stroke', 'filter', 'mask', 'clip-path', 'cursor',
                        'marker', 'marker-start', 'marker-mid', 'marker-end'}:
                self.css(value or '')
            if name in ('srcset', 'imagesrcset'):
                for candidate in (value or '').split(','):
                    fields = candidate.split()
                    if not fields or len(fields) > 2 or (len(fields) > 1 and not re.fullmatch(r'[0-9.]+[wx]', fields[1])):
                        self.unsafe = True
                    else:
                        self.paths.add(fields[0])
            if name in {'src', 'href', 'xlink:href', 'background', 'poster', 'data', 'lowsrc', 'dynsrc'}:
                if value and not value.startswith('#'):
                    if (
                        self.allow_self_contained_html
                        and tag == 'a'
                        and name == 'href'
                    ):
                        low = value.strip().lower()
                        if low.startswith(('https://', 'http://', 'mailto:')):
                            continue
                        if low.startswith(('javascript:', 'data:', 'vbscript:', 'file:', 'blob:')):
                            self.unsafe = True
                            continue
                    self.paths.add(value)


def references(data, fmt):
    markup = StaticReferences(allow_self_contained_html=(fmt in ('utf8-html', 'utf8-htm')))
    text = data.decode('utf-8-sig')
    if fmt == 'utf8-css':
        markup.css(text)
    else:
        if re.search(r'<!ENTITY|<!DOCTYPE\s+[^>]*(?:SYSTEM|PUBLIC|\[)|<!\[CDATA\[', text, re.I):
            markup.unsafe = True
        markup.feed(text)
        markup.close()
    return markup


def inspect_content(data, representation, *, subject, timeout=5.0, resources=None):
    start = time.monotonic()
    closure = sha256(representation.encode() + b'\0' + sha256(data).digest())

    def observed(result, reason):
        if time.monotonic() - start >= timeout:
            result, reason = 'unresolved', 'timeout'
        evidence = sha256(f'{RULES}|{subject}|{closure.hexdigest()}|{result}|{reason}'.encode()).hexdigest()
        return Observation(result, reason, closure.hexdigest(), evidence, sha256(data).hexdigest(),
                           len(data), representation, RULES, subject, result == 'passed' and reason == 'inspected')

    if DENY.search(data) or PRIVATE.search(data):
        return observed('failed', 'blocked-signature')
    if representation.startswith('ooxml-'):
        limits = ArchiveLimits(
            max_members=2048,
            max_total_uncompressed_bytes=48 * 1024 * 1024,
            max_member_uncompressed_bytes=48 * 1024 * 1024,
            max_compression_ratio=100.0,
        )
        try:
            with SafeZipArchive(data, limits=limits) as package:
                members = package.infolist()
                member_names = set(package.namelist())
                declared_printer_parts = set()
                referenced_printer_parts = set()
                if representation == 'ooxml-pptx':
                    if '[Content_Types].xml' in member_names:
                        try:
                            ct_tree = parse_xml_strict(package.read_member('[Content_Types].xml'), '[Content_Types].xml')
                            for el in ct_tree.iter():
                                tag_name = el.tag.split('}')[-1]
                                if tag_name == 'Default' and el.get('Extension', '').lower() == 'bin' and el.get('ContentType') == _PRINTER_SETTINGS_CONTENT_TYPE:
                                    declared_printer_parts.add('default:bin')
                                elif tag_name == 'Override' and el.get('ContentType') == _PRINTER_SETTINGS_CONTENT_TYPE:
                                    declared_printer_parts.add(el.get('PartName', '').lstrip('/'))
                        except (SafeArchiveError, SafeXmlError, ET.ParseError, BadZipFile, ValueError, OSError):
                            pass
                    if 'ppt/_rels/presentation.xml.rels' in member_names:
                        try:
                            rel_tree = parse_xml_strict(package.read_member('ppt/_rels/presentation.xml.rels'), 'ppt/_rels/presentation.xml.rels')
                            for el in rel_tree.iter():
                                if el.tag.split('}')[-1] == 'Relationship' and el.get('Type') == _PRINTER_SETTINGS_REL_TYPE:
                                    target = el.get('Target', '')
                                    if el.get('TargetMode', 'Internal') == 'Internal' and target and ':' not in target:
                                        referenced_printer_parts.add(posixpath.normpath(posixpath.join('ppt', target)).lstrip('/'))
                        except (SafeArchiveError, SafeXmlError, ET.ParseError, BadZipFile, ValueError, OSError):
                            pass
                for member in members:
                    if time.monotonic() - start >= timeout:
                        return observed('unresolved', 'timeout')
                    path = PurePosixPath(member.filename)
                    if member.is_dir():
                        continue
                    raw = package.read_member(member)
                    if DENY.search(raw) or PRIVATE.search(raw):
                        return observed('failed', 'blocked-member')
                    if path.suffix.lower() in ('.xml', '.rels') or member.filename == '_rels/.rels':
                        try:
                            decoded_xml = decode_xml_bytes_strict(raw, member.filename)
                            decoded_utf8 = decoded_xml.encode('utf-8')
                            if DENY.search(decoded_utf8) or PRIVATE.search(decoded_utf8):
                                return observed('failed', 'blocked-member')
                            tree = parse_xml_strict(raw, member.filename)
                        except SafeXmlError as xml_exc:
                            if xml_exc.code == 'xml-doctype-or-entity-forbidden':
                                return observed('failed', 'unsafe-xml')
                            if xml_exc.code in ('xml-nul-byte-forbidden', 'xml-unsupported-encoding', 'xml-decode-failed'):
                                return observed('unresolved', 'unknown-encoding')
                            return observed('unresolved', 'invalid-archive')
                        for node in tree.iter():
                            if node is tree and PRIVATE.search(''.join(node.itertext()).encode()):
                                return observed('failed', 'private-member')
                            if node.tag.split('}')[-1] == 'Relationship':
                                target = node.get('Target', '')
                                base = str(path.parent.parent)
                                member_path = posixpath.normpath(posixpath.join(base, target)).lstrip('/')
                                if (node.get('TargetMode', 'Internal') != 'Internal' or ':' in target
                                        or not target or member_path not in member_names):
                                    return observed('unresolved', 'missing-relationship')
                    elif representation == 'ooxml-pptx' and _valid_ooxml_printer_settings(
                        raw, member.filename, declared_printer_parts, referenced_printer_parts
                    ):
                        pass
                    elif not valid_image(
                        raw,
                        {'.png': 'png', '.jpeg': 'jpeg', '.jpg': 'jpeg'}.get(path.suffix.lower()),
                        allow_standard_meta=True,
                    ):
                        return observed('unresolved', 'unknown-member')
                    closure.update(sha256(member.filename.encode()).digest() + sha256(raw).digest())
        except SafeArchiveError as exc:
            if exc.code in (
                'archive-unsafe-path',
                'archive-encrypted-rejected',
                'archive-symlink-rejected',
                'archive-duplicate-member',
            ):
                return observed('failed', 'unsafe-archive')
            if exc.code in (
                'archive-member-limit-exceeded',
                'archive-uncompressed-limit-exceeded',
                'archive-member-uncompressed-limit-exceeded',
                'archive-compression-ratio-bomb',
                'archive-cd-size-limit-exceeded',
                'archive-overlapping-entries-forbidden',
            ):
                return observed('unresolved', 'archive-limit')
            return observed('unresolved', 'invalid-archive')
        except (BadZipFile, RuntimeError, ValueError, OSError, EOFError, ET.ParseError, zlib.error):
            return observed('unresolved', 'invalid-archive')
    elif representation.startswith('odf-'):
        expected_mime = _ODF_EXPECTED_MIME.get(representation)
        if expected_mime is None:
            return observed('unresolved', 'unsupported')
        limits = ArchiveLimits(
            max_members=2048,
            max_total_uncompressed_bytes=48 * 1024 * 1024,
            max_member_uncompressed_bytes=48 * 1024 * 1024,
            max_compression_ratio=100.0,
        )
        try:
            with SafeZipArchive(data, limits=limits) as package:
                members = package.infolist()
                file_member_names = {m.filename for m in members if not m.is_dir()}
                first_unresolved = None
                if not (_ODF_REQUIRED_MEMBERS <= file_member_names):
                    first_unresolved = 'invalid-archive'
                for member in members:
                    if time.monotonic() - start >= timeout:
                        return observed('unresolved', 'timeout')
                    is_dir = member.is_dir()
                    if _odf_has_forbidden_path(member.filename, is_dir=is_dir):
                        return observed('failed', 'blocked-member')
                    if is_dir:
                        continue
                    path = PurePosixPath(member.filename)
                    raw = package.read_member(member)
                    if DENY.search(raw) or PRIVATE.search(raw):
                        return observed('failed', 'blocked-member')
                    if member.filename == 'mimetype':
                        try:
                            mime_text = raw.decode('ascii').strip()
                        except UnicodeDecodeError:
                            return observed('failed', 'blocked-member')
                        if mime_text != expected_mime:
                            return observed('failed', 'blocked-member')
                    elif path.suffix.lower() in ('.xml', '.rdf'):
                        try:
                            decoded_xml = decode_xml_bytes_strict(raw, member.filename)
                            decoded_utf8 = decoded_xml.encode('utf-8')
                            if DENY.search(decoded_utf8) or PRIVATE.search(decoded_utf8):
                                return observed('failed', 'blocked-member')
                            if _XML_STYLESHEET_PI_RE.search(decoded_utf8):
                                return observed('failed', 'unsafe-xml')
                            tree = parse_xml_strict(raw, member.filename)
                        except SafeXmlError as xml_exc:
                            if xml_exc.code == 'xml-doctype-or-entity-forbidden':
                                return observed('failed', 'unsafe-xml')
                            if xml_exc.code in ('xml-nul-byte-forbidden', 'xml-unsupported-encoding', 'xml-decode-failed'):
                                first_unresolved = first_unresolved or 'unknown-encoding'
                            else:
                                first_unresolved = first_unresolved or 'invalid-archive'
                            closure.update(sha256(member.filename.encode()).digest() + sha256(raw).digest())
                            continue
                        itertext_bytes = ''.join(tree.itertext()).encode('utf-8')
                        if DENY.search(itertext_bytes):
                            return observed('failed', 'blocked-member')
                        if PRIVATE.search(itertext_bytes):
                            return observed('failed', 'private-member')
                        low_parts = tuple(seg.lower() for seg in path.parts if seg not in ('', '.'))
                        is_manifest_xml = (
                            member.filename.lower() == 'meta-inf/manifest.xml'
                            or path.name.lower().endswith('manifest.xml')
                            or 'meta-inf' in low_parts[:-1]
                        )
                        base_dir = posixpath.dirname(member.filename)
                        for idx, node in enumerate(tree.iter()):
                            if (idx & 0xFFF) == 0 and time.monotonic() - start >= timeout:
                                return observed('unresolved', 'timeout')
                            tag_local = node.tag.split('}')[-1].lower()
                            if (
                                (is_manifest_xml and tag_local in _ODF_ENCRYPTED_MANIFEST_TAGS)
                                or tag_local in ('encryption-data', 'key-derivation', 'start-key-generation')
                            ):
                                return observed('failed', 'unsafe-archive')
                            if tag_local in _ODF_FORBIDDEN_XML_TAGS:
                                return observed('failed', 'blocked-member')
                            tag_lower = node.tag.lower()
                            if (
                                (tag_local == 'module' and ('script' in tag_lower or tag_lower.startswith('{http://openoffice.org/2000/script}')))
                                or (tag_local in ('library', 'element') and tag_lower.startswith(_ODF_SCRIPT_LIBRARY_NS_PREFIXES))
                            ):
                                return observed('failed', 'blocked-member')
                            manifest_full_path = None
                            manifest_media_type = None
                            for attr_key, attr_val in node.attrib.items():
                                attr_local = attr_key.split('}')[-1].lower()
                                val_str = attr_val or ''
                                val_utf8 = val_str.encode('utf-8')
                                if DENY.search(val_utf8):
                                    return observed('failed', 'blocked-member')
                                if PRIVATE.search(val_utf8):
                                    return observed('failed', 'private-member')
                                if attr_local == 'macro-name':
                                    return observed('failed', 'blocked-member')
                                if attr_key == _XML_BASE_ATTR:
                                    base_clean = val_str.strip()
                                    if (
                                        any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in val_str)
                                        or ':' in base_clean
                                        or '//' in base_clean
                                        or '\\' in base_clean
                                        or '..' in base_clean
                                        or base_clean.startswith('/')
                                    ):
                                        return observed('failed', 'blocked-member')
                                if is_manifest_xml and tag_local == 'file-entry':
                                    if attr_local == 'full-path':
                                        manifest_full_path = val_str
                                    elif attr_local == 'media-type':
                                        manifest_media_type = val_str
                                if attr_local != 'href':
                                    continue
                                if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in val_str) or '\\' in val_str:
                                    return observed('failed', 'blocked-member')
                                raw_href = val_str.strip()
                                low_href = raw_href.lower()
                                if low_href.startswith(_ODF_DANGEROUS_HREF_SCHEMES):
                                    return observed('failed', 'blocked-member')
                                if tag_local == 'a':
                                    if raw_href.startswith('#') or low_href.startswith(('http://', 'https://', 'mailto:')):
                                        continue
                                    if raw_href.startswith('//') or ':' in raw_href or raw_href.startswith('/'):
                                        return observed('failed', 'blocked-member')
                                    rel_target = raw_href.split('#', 1)[0]
                                    if not rel_target:
                                        first_unresolved = first_unresolved or 'missing-relationship'
                                        continue
                                    joined = posixpath.join(base_dir, rel_target) if base_dir else rel_target
                                    norm_target = posixpath.normpath(joined)
                                    if norm_target in ('', '.', '..') or norm_target.startswith('../') or norm_target.startswith('/'):
                                        return observed('failed', 'blocked-member')
                                    if norm_target not in file_member_names:
                                        first_unresolved = first_unresolved or 'missing-relationship'
                                else:
                                    if ':' in raw_href or raw_href.startswith('//'):
                                        return observed('failed', 'blocked-member')
                                    if tag_local == 'file-entry' and raw_href in ('', '/'):
                                        continue
                                    if raw_href.startswith('/'):
                                        return observed('failed', 'blocked-member')
                                    rel_target = raw_href.split('#', 1)[0]
                                    if not rel_target:
                                        first_unresolved = first_unresolved or 'missing-relationship'
                                        continue
                                    joined = posixpath.join(base_dir, rel_target) if base_dir else rel_target
                                    norm_target = posixpath.normpath(joined)
                                    if norm_target in ('', '.', '..') or norm_target.startswith('../') or norm_target.startswith('/'):
                                        return observed('failed', 'blocked-member')
                                    if norm_target not in file_member_names:
                                        first_unresolved = first_unresolved or 'missing-relationship'
                            if is_manifest_xml and tag_local == 'file-entry':
                                if manifest_media_type and manifest_media_type.strip().lower() in _ODF_DANGEROUS_MANIFEST_MIMES:
                                    return observed('failed', 'blocked-member')
                                if manifest_full_path is not None:
                                    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in manifest_full_path) or '\\' in manifest_full_path:
                                        return observed('failed', 'blocked-member')
                                    fp_clean = manifest_full_path.strip()
                                    if ':' in fp_clean or fp_clean.startswith('//'):
                                        return observed('failed', 'blocked-member')
                                    if fp_clean == '/':
                                        if manifest_media_type and manifest_media_type.strip().lower() != expected_mime:
                                            return observed('failed', 'blocked-member')
                                    elif fp_clean:
                                        if fp_clean.startswith('/') or '..' in PurePosixPath(fp_clean).parts:
                                            return observed('failed', 'blocked-member')
                                        if _odf_has_forbidden_path(fp_clean, is_dir=fp_clean.endswith('/')):
                                            return observed('failed', 'blocked-member')
                    elif not valid_image(
                        raw,
                        {'.png': 'png', '.jpeg': 'jpeg', '.jpg': 'jpeg'}.get(path.suffix.lower()),
                        allow_standard_meta=True,
                    ):
                        first_unresolved = first_unresolved or 'unknown-member'
                    closure.update(sha256(member.filename.encode()).digest() + sha256(raw).digest())
                if first_unresolved is not None:
                    return observed('unresolved', first_unresolved)
        except SafeArchiveError as exc:
            if exc.code in (
                'archive-unsafe-path',
                'archive-encrypted-rejected',
                'archive-symlink-rejected',
                'archive-duplicate-member',
            ):
                return observed('failed', 'unsafe-archive')
            if exc.code in (
                'archive-member-limit-exceeded',
                'archive-uncompressed-limit-exceeded',
                'archive-member-uncompressed-limit-exceeded',
                'archive-compression-ratio-bomb',
                'archive-cd-size-limit-exceeded',
                'archive-overlapping-entries-forbidden',
            ):
                return observed('unresolved', 'archive-limit')
            return observed('unresolved', 'invalid-archive')
        except (BadZipFile, RuntimeError, ValueError, OSError, EOFError, ET.ParseError, zlib.error):
            return observed('unresolved', 'invalid-archive')
    elif representation == 'pdf':
        if re.search(rb'/(?:JavaScript|JS|Launch|OpenAction|AA|EmbeddedFile|Encrypt|RichMedia|URI|ObjStm)\b', data):
            return observed('failed', 'active-pdf')
        if b'stream' in data or b'#' in data:
            return observed('unresolved', 'unsupported-pdf-region')
    elif representation.startswith('utf8-'):
        if representation in ('utf8-html', 'utf8-htm', 'utf8-svg', 'utf8-css', 'utf8-xml'):
            markup = references(data, representation)
            for name, evidence in sorted((resources or {}).items()):
                closure.update(sha256(name.encode()).digest() + bytes.fromhex(evidence))
            if markup.unsafe or markup.paths != set(resources or {}):
                return observed('unresolved', 'unverified-resource')
        if b'\0' in data:
            return observed('unresolved', 'binary-text')
    elif not valid_image(data, representation):
        return observed('unresolved', 'unsupported')
    return observed('passed', 'inspected')


def evaluate_predicates(data, representation, observation, *, scope, subject, authorized, now, expires, resources=None):
    """Produce separate private-attachment policy records, retained with the exact subject."""
    if (not isinstance(observation, Observation) or observation.digest != sha256(data).hexdigest()
            or observation.length != len(data) or observation.representation != representation
            or observation.rules != RULES or observation.subject != subject
            or observation.outcome not in ('passed', 'failed', 'unresolved')
            or observation != inspect_content(data, representation, subject=subject, resources=resources)
            and observation.outcome == 'passed'):
        raise ValueError('scan-attestation-mismatch')
    private = PRIVATE.search(data)
    checks = {
        'content': not DENY.search(data) and observation.complete,
        'interpretation': observation.complete and observation.outcome == 'passed' and representation.startswith(
            ('utf8-', 'ooxml-', 'odf-', 'png', 'jpeg', 'pdf')),
        'export': authorized and private is None and now < expires,
    }
    return {name: dict(subject=subject, scope=scope, rule=RULES, issued=now, expires=expires,
                       purpose='session-file-delivery', allowed=allowed, evidence=observation.evidence)
            for name, allowed in checks.items()}
