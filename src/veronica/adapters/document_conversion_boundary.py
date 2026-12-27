"""Text-only companion extraction in a bounded subprocess. No rendering or external relationships."""
import io
import json
import re
import posixpath
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

_SRC_ROOT = str(Path(__file__).resolve().parents[2])
if _SRC_ROOT not in sys.path:
    sys.path.insert(0, _SRC_ROOT)

from veronica.safe_archive import ArchiveLimits, SafeArchiveError, SafeZipArchive, parse_xml_strict

FORMATS = {'.pdf', '.docx', '.pptx', '.xlsx'}
MAX_TEXT = 2 * 1024 * 1024


def _extract(data, fmt):
    sections = []
    partial = False
    size = 0

    def add(label, text):
        nonlocal partial, size
        text = text.strip()
        if not text:
            partial = True
            return
        section = '## ' + label + '\n\n' + text + '\n'
        size += len(section.encode())
        if size > MAX_TEXT:
            partial = True
            return
        sections.append(section)

    if fmt == '.pdf':
        try:
            from pypdf import PdfReader
        except ImportError:
            return 'unsupported', ''
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted:
            return 'failed', ''
        for i, page in enumerate(reader.pages):
            if i >= 300:
                partial = True
                break
            add(f'Page {i + 1}', page.extract_text())
    else:
        try:
            with SafeZipArchive(
                data,
                limits=ArchiveLimits(
                    max_members=2048,
                    max_total_uncompressed_bytes=48 * 1024 * 1024,
                    max_member_uncompressed_bytes=16 * 1024 * 1024,
                ),
            ) as archive:
                names = archive.namelist()
                if any('vbaproject' in n.lower() or 'externallinks/' in n.lower() for n in names):
                    return 'failed', ''

                def read(name):
                    raw = archive.read_member(name)
                    return parse_xml_strict(raw, name)

                def text(node):
                    return ''.join(
                        t.text or '' for t in node.findall('.//{*}t'))

                # Resolve only fixed internal member names. Never follow relationship targets.
                if fmt == '.docx':
                    doc = read('word/document.xml')
                    add('Document', '\n'.join(text(p) for p in doc.findall('.//{*}p')))
                    partial = True  # Pagination depends on the original layout engine.
                else:
                    slides = fmt == '.pptx'
                    pattern = r'ppt/slides/slide(\d+)\.xml' if slides else r'xl/worksheets/sheet(\d+)\.xml'
                    base = 'ppt' if slides else 'xl'
                    main = 'presentation.xml' if slides else 'workbook.xml'
                    rels = read(f'{base}/_rels/{main}.rels')
                    targets = {}
                    for rel in rels:
                        if rel.get('TargetMode', 'Internal') != 'Internal':
                            continue
                        target = posixpath.normpath(posixpath.join(base, rel.get('Target', ''))).lstrip('/')
                        if re.fullmatch(pattern, target):
                            targets[rel.get('Id')] = target
                    order = read(f'{base}/{main}').findall('./{*}sldIdLst/{*}sldId' if slides else './{*}sheets/{*}sheet')
                    parts = []
                    for number, node in enumerate(order, 1):
                        rid = next((v for k, v in node.attrib.items() if k.endswith('}id')), None)
                        if not rid or rid not in targets:
                            partial = True
                            continue
                        label = f'Slide {number}' if slides else f'Worksheet {number} ' + node.get('name', '')
                        parts.append((label, targets[rid]))
                    strings = []
                    if not slides and 'xl/sharedStrings.xml' in names:
                        strings = [text(s) for s in read('xl/sharedStrings.xml')]
                    for label, name in parts:
                        root = read(name)
                        if slides:
                            add(f'{label} ({name})', '\n'.join(text(p) for p in root.findall('.//{*}p')))
                        else:
                            cells = []
                            for cell in root.findall('.//{*}c'):
                                value = cell.findtext('{*}v') or text(cell)
                                if cell.get('t') == 's':
                                    value = strings[int(value)]
                                if cell.find('{*}f') is not None:
                                    partial = True
                                cells.append(cell.get('r', '?') + ': ' + value)
                            add(f'{label} ({name})', '\n'.join(cells))
                partial |= any('/media/' in n or '/charts/' in n for n in names)
        except SafeArchiveError:
            return 'failed', ''
    if not sections:
        return 'failed', ''
    return ('partial' if partial else 'success'), '# Untrusted document text\n\n' + '\n'.join(sections)


def convert(data, fmt):
    if fmt not in FORMATS:
        return 'unsupported', b''
    try:
        proc = subprocess.run([sys.executable, '-B', '-I', str(Path(__file__).resolve()), fmt],
                              input=data, capture_output=True, timeout=20, env={}, check=True)
        status, text = json.loads(proc.stdout)
        return status, text.encode()
    except (ValueError, OSError, subprocess.SubprocessError):
        return 'failed', b''


if __name__ == '__main__':
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (12, 12))
    if sys.platform.startswith('linux'):
        resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    print(json.dumps(_extract(sys.stdin.buffer.read(), sys.argv[1]), ensure_ascii=False))
