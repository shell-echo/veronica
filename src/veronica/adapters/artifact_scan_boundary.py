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


def valid_image(data, fmt):
    """Decode only bounded, inspectable image representations."""
    if fmt == 'jpeg':
        try:
            from PIL import Image
        except ImportError:
            return False
        try:
            with Image.open(BytesIO(data), formats=['JPEG']) as image:
                if (image.width * image.height > 12_000_000 or image.mode not in ('RGB', 'L')
                        or any(marker != 'APP0' or not raw.startswith(b'JFIF\0') or len(raw) != 14
                               for marker, raw in image.applist)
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
            channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(payload[9])
            if not channels or not width or not height or width * height > 12_000_000 or max(width, height) > 32768:
                return False
            stride = width * channels + 1
        elif tag == b'IDAT':
            compressed.extend(payload)
        elif tag == b'IEND' and n == 0 and offset == len(data):
            decoder = zlib.decompressobj()
            try:
                pixels = decoder.decompress(compressed, stride * height + 1)
            except zlib.error:
                return False
            return (decoder.eof and not decoder.unused_data and len(pixels) == stride * height
                    and max(pixels[::stride]) <= 4 and not PRIVATE.search(pixels) and not DENY.search(pixels))
        elif compressed or (tag, n) not in ((b'pHYs', 9), (b'sRGB', 1), (b'gAMA', 4), (b'cHRM', 32)):
            return False
    return False


CSS_REFERENCE = re.compile(
    r"""@import\s+['"]([^'"]+)['"]|url\(\s*['"]?([^'"()\s]+)['"]?\s*\)""", re.I)


class StaticReferences(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = set()
        self.unsafe = False
        self.in_style = False

    def css(self, text):
        if re.search(r'\\|/\*|image-set|expression\s*\(|-moz-binding', text, re.I):
            self.unsafe = True
        for match in CSS_REFERENCE.finditer(text):
            ref = match[1] or match[2]
            if not ref.startswith('#'):
                self.paths.add(ref)
        remaining = CSS_REFERENCE.sub(' asset ', text)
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
        if ':' in tag or tag in {'script', 'iframe', 'embed', 'object', 'base', 'form', 'frame', 'portal', 'animate', 'set'}:
            self.unsafe = True
        for name, value in attrs:
            if ':' in name and name not in {'xlink:href', 'xmlns:xlink', 'xml:lang', 'xml:space'}:
                self.unsafe = True
            if name.startswith('on') or name in {'http-equiv', 'srcdoc', 'ping', 'action',
                                                  'formaction', 'archive', 'codebase', 'manifest'}:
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
                    self.paths.add(value)


def references(data, fmt):
    markup = StaticReferences()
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
                    elif not valid_image(raw, {'.png': 'png', '.jpeg': 'jpeg', '.jpg': 'jpeg'}.get(path.suffix.lower())):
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
            ('utf8-', 'ooxml-', 'png', 'jpeg', 'pdf')),
        'export': authorized and private is None and now < expires,
    }
    return {name: dict(subject=subject, scope=scope, rule=RULES, issued=now, expires=expires,
                       purpose='session-file-delivery', allowed=allowed, evidence=observation.evidence)
            for name, allowed in checks.items()}
