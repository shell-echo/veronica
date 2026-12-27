"""Bounded structural checks selected by the server before publication."""
from pathlib import PurePosixPath
import mimetypes
import csv
from dataclasses import dataclass
from io import BytesIO, StringIO
import json
import re
from zipfile import BadZipFile, ZipFile
from urllib.parse import unquote, urlsplit

from veronica.adapters.artifact_scan_boundary import references, inspect_content
from veronica.adapters.artifact_blob_boundary import output_path, snapshot
from veronica.safe_archive import ArchiveLimits, SafeArchiveError, SafeZipArchive

OFFICE = {'.docx': 'word/document.xml', '.xlsx': 'xl/workbook.xml', '.pptx': 'ppt/presentation.xml'}
TEXT = {'.txt', '.md', '.csv', '.json', '.html', '.htm', '.css', '.xml', '.py', '.svg'}


def describe(path, data):
    suffix = PurePosixPath(path).suffix.lower()
    media = mimetypes.guess_type(path)[0] or 'application/octet-stream'
    if suffix in TEXT:
        data.decode('utf-8-sig')
        return media, 'utf8-' + suffix[1:]
    if suffix in OFFICE and data.startswith(b'PK\x03\x04'):
        return media, 'ooxml-' + suffix[1:]
    if suffix == '.pdf' and data.startswith(b'%PDF-') and data.rstrip().endswith(b'%%EOF'):
        return 'application/pdf', 'pdf'
    if suffix == '.png' and data.startswith(b'\x89PNG\r\n\x1a\n') and data.endswith(b'IEND\xaeB`\x82'):
        return 'image/png', 'png'
    if suffix in ('.jpg', '.jpeg') and data.startswith(b'\xff\xd8\xff') and data.endswith(b'\xff\xd9'):
        return 'image/jpeg', 'jpeg'
    raise ValueError('unsupported-representation')


@dataclass(frozen=True)
class AcceptanceRules:
    headings: tuple[str, ...] = ()
    columns: tuple[str, ...] = ()


def accept(path, data, execute, rules):
    if not data:
        raise ValueError('empty-file')
    media, representation = describe(path, data)
    suffix = PurePosixPath(path).suffix.lower()
    if suffix == '.json':
        def invalid(value):
            raise ValueError('invalid-json-number')
        json.loads(data.decode('utf-8-sig'), parse_constant=invalid)
    elif suffix == '.csv':
        rows = csv.reader(StringIO(data.decode('utf-8-sig'), newline=''), strict=True)
        try:
            header = tuple(c.strip() for c in next(rows, []))
            if (not header or not all(header) or len(set(header)) != len(header)
                    or not set(rules.columns).issubset(header) or any(len(row) != len(header) for row in rows)):
                raise ValueError('invalid-csv-columns')
        except csv.Error as exc:
            raise ValueError('invalid-csv') from exc
    elif suffix == '.md':
        headings = set()
        fence = ''
        for line in data.decode('utf-8-sig').splitlines():
            if fence:
                if line.strip().startswith(fence):
                    fence = ''
                continue
            marker = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
            if marker:
                fence = marker[1]
            elif re.match(r'^ {0,3}#{1,6}\s+\S', line):
                headings.add(line.strip().lstrip('#').strip())
        if not headings or not set(rules.headings).issubset(headings):
            raise ValueError('missing-markdown-heading')
    elif suffix in OFFICE:
        try:
            with SafeZipArchive(
                data,
                limits=ArchiveLimits(
                    max_members=2048,
                    max_total_uncompressed_bytes=48 * 1024 * 1024,
                    max_member_uncompressed_bytes=16 * 1024 * 1024,
                ),
            ) as archive:
                for member in ('[Content_Types].xml', '_rels/.rels', OFFICE[suffix]):
                    if not archive.read_member(member):
                        raise ValueError('empty-office-member')
        except (SafeArchiveError, BadZipFile, KeyError) as exc:
            raise ValueError('invalid-office-container') from exc
    resources, assets = close_resources(path, data, representation, execute)
    return media, representation, resources, assets


def close_resources(path, data, fmt, execute):
    """Walk only a bounded, relative subtree of the selected output directory."""
    import hashlib
    assets = {}
    inspected = {}
    total = len(data)
    root = PurePosixPath(path).parent

    def visit(parent, content, representation, depth, ancestors):
        nonlocal total
        refs = {}
        height = 0
        if representation not in ('utf8-html', 'utf8-htm', 'utf8-css'):
            return refs, height
        markup = references(content, representation)
        if markup.unsafe:
            raise ValueError('unsafe-resource')
        for value in sorted(markup.paths):
            if depth >= 4 or len(value) > 256:
                raise ValueError('resource-depth-limit')
            url = urlsplit(value)
            name = unquote(url.path)
            if (url.netloc or url.scheme or not name or name.startswith('/') or '..' in name.split('/')
                    or '\\' in name or url.query or '%' in name or url.fragment or value != value.strip()):
                raise ValueError('unsafe-resource')
            target = output_path(str(PurePosixPath(parent).parent / name))
            if target in ancestors:
                raise ValueError('resource-cycle')
            if target not in inspected:
                if len(assets) >= 32:
                    raise ValueError('resource-count-limit')
                raw, version = snapshot(target, execute)
                total += len(raw)
                if total > 32 * 1024 * 1024 or not raw:
                    raise ValueError('invalid-resource-size')
                media, kind = describe(target, raw)
                if kind not in ('png', 'jpeg', 'utf8-css', 'utf8-svg'):
                    raise ValueError('unsupported-resource')
                relative = str(PurePosixPath(target).relative_to(root))
                assets[relative] = (media, raw)
                children, child_height = visit(target, raw, kind, depth + 1, ancestors | {target})
                observation = inspect_content(raw, kind, subject=version, resources=children)
                if observation.outcome != 'passed':
                    raise ValueError('unsafe-resource')
                inspected[target] = hashlib.sha256((relative + observation.evidence).encode()).hexdigest(), child_height
            refs[value], child_height = inspected[target]
            height = max(height, 1 + child_height)
            if depth + height > 4:
                raise ValueError('resource-depth-limit')
        return refs, height

    return visit(path, data, fmt, 0, {path})[0], assets
