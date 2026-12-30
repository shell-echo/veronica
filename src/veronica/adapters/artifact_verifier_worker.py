"""Standalone deterministic multi-format artifact verifier executed inside sandbox."""
import ast
import base64
import csv
import fcntl
import hashlib
from html.parser import HTMLParser
from io import BytesIO, StringIO
import json
import math
import os
from pathlib import Path
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_ZIP_MEMBERS = 1024
MAX_ZIP_UNCOMPRESSED = 48 * 1024 * 1024
MAX_MEMBER_BYTES = 16 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100.0
MIN_RATIO_CHECK_BYTES = 256 * 1024
MAX_SLIDES = 200
MAX_RELS = 2048
MAX_SHAPES_PER_SLIDE = 120
MAX_INLINE_SCRIPTS = 32
PLACEHOLDER_RE = re.compile(
    r'(?:\b(?:TODO|TBD|FIXME|XXX)\b|Lorem ipsum|Click to add (?:title|text|subtitle)|\[(?:待补充|TBD|TODO|占位)\])',
    re.IGNORECASE,
)
XLSX_ERROR_TOKENS = frozenset(('#REF!', '#NAME?', '#DIV/0!', '#VALUE!', '#N/A', '#NUM!', '#NULL!'))
CDN_HOST_RE = re.compile(r'https?://(?:cdn\.jsdelivr\.net|unpkg\.com|cdnjs\.cloudflare\.com|fonts\.googleapis\.com)/', re.I)
XML_DECL_ENC_RE = re.compile(rb'^\s*<\?xml\b[^>]*\bencoding\s*=\s*["\']([A-Za-z0-9._\-]+)["\']', re.I)
XML_DANGEROUS_RE = re.compile(r'<!\s*(?:DOCTYPE|ENTITY)\b', re.I)
XML_DECL_STRIP_RE = re.compile(r'^\s*<\?xml\b[^?]*\?>', re.I)
ALLOWED_XML_ENCODINGS = {
    'utf-8': 'utf-8', 'utf8': 'utf-8', 'us-ascii': 'ascii', 'ascii': 'ascii',
    'iso-8859-1': 'latin-1', 'iso8859-1': 'latin-1', 'latin-1': 'latin-1', 'latin1': 'latin-1',
    'utf-16': 'utf-16', 'utf16': 'utf-16', 'utf-16le': 'utf-16-le', 'utf-16-le': 'utf-16-le',
    'utf-16be': 'utf-16-be', 'utf-16-be': 'utf-16-be',
    'utf-32': 'utf-32', 'utf32': 'utf-32', 'utf-32le': 'utf-32-le', 'utf-32-le': 'utf-32-le',
    'utf-32be': 'utf-32-be', 'utf-32-be': 'utf-32-be',
}
OOXML_REL_ID_ATTRS = (
    '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id',
    '{http://purl.oclc.org/ooxml/officeDocument/relationships}id',
)
OOXML_SLIDE_REL_TYPES = frozenset((
    'http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide',
    'http://purl.oclc.org/ooxml/officeDocument/relationships/slide',
))
OOXML_SHEET_REL_TYPES = frozenset((
    'http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet',
    'http://purl.oclc.org/ooxml/officeDocument/relationships/worksheet',
    'http://schemas.openxmlformats.org/officeDocument/2006/relationships/chartsheet',
    'http://purl.oclc.org/ooxml/officeDocument/relationships/chartsheet',
    'http://schemas.openxmlformats.org/officeDocument/2006/relationships/dialogsheet',
    'http://purl.oclc.org/ooxml/officeDocument/relationships/dialogsheet',
))
MAX_XLSX_SHEETS = 128


def _parse_ooxml_rels(rels_root, base_dir):
    """Parse an OOXML .rels XML root strictly, rejecting duplicate IDs and resolving internal paths."""
    rels = {}
    seen_ids = set()
    for rel_idx, r in enumerate(rels_root):
        if rel_idx >= MAX_RELS:
            raise ValueError('excessive-rels')
        if r.tag.rsplit('}', 1)[-1] != 'Relationship':
            continue
        rid = r.get('Id')
        if rid:
            if rid in seen_ids:
                raise ValueError(f'duplicate-rel-id:{rid}')
            seen_ids.add(rid)
        tgt = r.get('Target')
        rtype = r.get('Type') or ''
        tmode = (r.get('TargetMode') or '').strip().lower()
        if not rid or tgt is None:
            continue
        is_ext = tmode == 'external'
        norm_tgt = ''
        if not is_ext:
            raw_t = tgt.strip()
            if raw_t.startswith('/'):
                norm_tgt = posixpath.normpath(raw_t.lstrip('/'))
            else:
                norm_tgt = posixpath.normpath(posixpath.join(base_dir, raw_t))
            if norm_tgt.startswith('..') or norm_tgt == '.':
                norm_tgt = ''
        rels[rid] = (norm_tgt, rtype, is_ext)
    return rels


def _defect(severity, code, location, message, suggested_fix):
    return {
        'severity': severity,
        'code': code,
        'location': location,
        'message': message,
        'suggested_fix': suggested_fix,
    }


def _detect_xml_encoding(raw):
    if raw.startswith(b'\xff\xfe\x00\x00'):
        return 'utf-32-le'
    if raw.startswith(b'\x00\x00\xfe\xff'):
        return 'utf-32-be'
    if raw.startswith(b'\xff\xfe'):
        return 'utf-16-le'
    if raw.startswith(b'\xfe\xff'):
        return 'utf-16-be'
    if raw.startswith(b'\xef\xbb\xbf'):
        return 'utf-8-sig'
    # Heuristic for BOM-less UTF-16/UTF-32
    head = raw[:64]
    if b'\x00\x00\x00<' in head:
        return 'utf-32-be'
    if b'<\x00\x00\x00' in head:
        return 'utf-32-le'
    if b'\x00<' in head:
        return 'utf-16-be'
    if b'<\x00' in head:
        return 'utf-16-le'
    m = XML_DECL_ENC_RE.match(raw[:512])
    if m:
        decl = m.group(1).decode('ascii', 'ignore').strip().lower()
        enc = ALLOWED_XML_ENCODINGS.get(decl)
        if not enc:
            raise ValueError('xml-unsupported-encoding')
        return enc
    return 'utf-8'


def _parse_xml_strict(raw):
    enc = _detect_xml_encoding(raw)
    try:
        text = raw.decode(enc)
    except UnicodeDecodeError as exc:
        raise ValueError('xml-decode-error') from exc
    if '\x00' in text:
        raise ValueError('xml-nul-byte-forbidden')
    if XML_DANGEROUS_RE.search(text):
        raise ValueError('xml-doctype-forbidden')
    # Normalize XML declaration encoding so ElementTree parses decoded Unicode cleanly
    clean = XML_DECL_STRIP_RE.sub('', text, count=1)
    return ET.fromstring(clean.encode('utf-8'))


def _safe_read_zip_member(zf, name, budget):
    info = zf.getinfo(name)
    if info.file_size > MAX_MEMBER_BYTES:
        raise ValueError('zip-member-too-large')
    chunks = []
    total = 0
    with zf.open(info, 'r') as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            total += len(chunk)
            budget['read_bytes'] += len(chunk)
            if total > MAX_MEMBER_BYTES:
                raise ValueError('zip-member-too-large')
            if budget['read_bytes'] > MAX_ZIP_UNCOMPRESSED:
                raise ValueError('zip-uncompressed-limit')
            chunks.append(chunk)
    if total != info.file_size:
        raise ValueError('zip-size-mismatch')
    if total >= MIN_RATIO_CHECK_BYTES and info.compress_size > 0:
        if (total / info.compress_size) > MAX_COMPRESSION_RATIO:
            raise ValueError('zip-compression-ratio')
    return b''.join(chunks)


def _open_safe_zip(data):
    zf = ZipFile(BytesIO(data), 'r')
    infos = zf.infolist()
    if len(infos) > MAX_ZIP_MEMBERS:
        zf.close()
        raise ValueError('zip-too-many-members')
    seen_names = set()
    total_declared = 0
    for info in infos:
        if info.flag_bits & 0x1:
            zf.close()
            raise ValueError('zip-encrypted-forbidden')
        mode = info.external_attr >> 16
        if stat.S_ISLNK(mode):
            zf.close()
            raise ValueError('zip-symlink-forbidden')
        if info.filename in seen_names:
            zf.close()
            raise ValueError('zip-duplicate-member')
        seen_names.add(info.filename)
        total_declared += info.file_size
        if total_declared > MAX_ZIP_UNCOMPRESSED:
            zf.close()
            raise ValueError('zip-uncompressed-limit')
    return zf


def _precheck_office_archive(zf):
    """Decompress and verify EVERY archive member (size, ratio, cumulative cap) and EVERY XML/rels file."""
    budget = {'read_bytes': 0}
    member_cache = {}
    xml_cache = {}
    for info in zf.infolist():
        if info.is_dir():
            continue
        raw = _safe_read_zip_member(zf, info.filename, budget)
        member_cache[info.filename] = raw
        low = info.filename.lower()
        if low.endswith(('.xml', '.rels', '.vml')):
            xml_cache[info.filename] = _parse_xml_strict(raw)
    return member_cache, xml_cache


def _verify_pptx(data, path, render_check, defects, metrics, previews, checks_skipped):
    try:
        zf = _open_safe_zip(data)
    except (BadZipFile, ValueError) as exc:
        defects.append(_defect('blocking', 'pptx_invalid_archive', path, f'Invalid PPTX archive: {exc}', 'Regenerate using python-pptx.'))
        return
    with zf:
        try:
            member_cache, xml_cache = _precheck_office_archive(zf)
        except Exception as exc:
            defects.append(_defect('blocking', 'pptx_invalid_archive', path, f'Archive security pre-check failed: {exc}', 'Regenerate a clean PPTX without malformed or unsafe XML/ZIP members.'))
            return
        names = set(member_cache.keys())
        if 'ppt/presentation.xml' not in xml_cache:
            defects.append(_defect('blocking', 'pptx_missing_presentation_xml', path, 'Missing ppt/presentation.xml.', 'Ensure valid PPTX package structure.'))
            return
        pres_root = xml_cache['ppt/presentation.xml']

        sld_sz = pres_root.find('.//{*}sldSz')
        slide_cx = int(sld_sz.get('cx', '9144000')) if sld_sz is not None else 9144000
        slide_cy = int(sld_sz.get('cy', '5143500')) if sld_sz is not None else 5143500

        targets = {}
        if 'ppt/_rels/presentation.xml.rels' in xml_cache:
            try:
                targets = _parse_ooxml_rels(xml_cache['ppt/_rels/presentation.xml.rels'], 'ppt')
            except ValueError as exc:
                code = 'pptx_duplicate_rel_id' if str(exc).startswith('duplicate-rel-id:') else 'pptx_excessive_rels'
                defects.append(_defect('blocking', code, 'ppt/_rels/presentation.xml.rels', f'Invalid presentation relationships: {exc}', 'Ensure every relationship Id in presentation.xml.rels is unique and bounded.'))
                return

        slide_files = []
        seen_rids = set()
        seen_slides = set()
        sld_id_lst = pres_root.find('.//{*}sldIdLst')
        if sld_id_lst is not None:
            sld_nodes = sld_id_lst.findall('{*}sldId')
            for s_ord, sld in enumerate(sld_nodes, 1):
                rid = None
                for rel_attr in OOXML_REL_ID_ATTRS:
                    if rel_attr in sld.attrib:
                        rid = sld.attrib[rel_attr]
                        break
                if not rid:
                    defects.append(_defect('blocking', 'pptx_missing_slide_ref', f'sldId #{s_ord}', 'Slide entry lacks OOXML relationships r:id attribute.', 'Rebuild presentation.xml relationships cleanly.'))
                    return
                if rid in seen_rids:
                    defects.append(_defect('blocking', 'pptx_duplicate_slide_ref', rid, f'Duplicate slide relationship id `{rid}` in presentation.xml.', 'Ensure each slide ID references a unique slide relationship.'))
                    return
                seen_rids.add(rid)
                rel_entry = targets.get(rid)
                if rel_entry is None:
                    defects.append(_defect('blocking', 'pptx_broken_slide_ref', rid, f'Slide relationship `{rid}` not found in presentation.xml.rels.', 'Fix broken slide relationship target in presentation.xml.rels.'))
                    return
                sf, rtype, is_ext = rel_entry
                if is_ext or not sf or sf not in xml_cache:
                    defects.append(_defect('blocking', 'pptx_broken_slide_ref', rid, f'Slide relationship `{rid}` points to external or missing target `{sf}`.', 'Ensure slide relationship points to an internal slide XML part.'))
                    return
                if rtype not in OOXML_SLIDE_REL_TYPES:
                    defects.append(_defect('blocking', 'pptx_invalid_slide_target', rid, f'Slide relationship `{rid}` has non-slide type `{rtype}`.', 'Use the OOXML slide relationship type for slide entries.'))
                    return
                if xml_cache[sf].tag.rsplit('}', 1)[-1] != 'sld':
                    defects.append(_defect('blocking', 'pptx_invalid_slide_target', sf, f'Slide target `{sf}` root element is not <p:sld>.', 'Point slide relationship to a genuine slide XML part.'))
                    return
                if sf in seen_slides:
                    defects.append(_defect('blocking', 'pptx_duplicate_slide_ref', sf, 'Multiple slide entries reference the same slide XML target.', 'Ensure each slide ID references a unique slide XML.'))
                    return
                seen_slides.add(sf)
                slide_files.append(sf)
        else:
            slide_files = sorted(n for n in names if re.fullmatch(r'ppt/slides/slide[0-9]+\.xml', n))

        if len(slide_files) > MAX_SLIDES:
            defects.append(_defect('blocking', 'pptx_too_many_slides', path, f'Slide count {len(slide_files)} exceeds safety limit ({MAX_SLIDES}).', 'Split into smaller presentations.'))
            return
        metrics['slide_count'] = len(slide_files)
        metrics['slide_size_emu'] = [slide_cx, slide_cy]
        if not slide_files:
            defects.append(_defect('blocking', 'pptx_no_slides', path, 'Presentation contains 0 slides.', 'Add content slides before exporting.'))
            return

        for idx, sfile in enumerate(slide_files, 1):
            loc = f'slide {idx}'
            sroot = xml_cache.get(sfile)
            if sroot is None:
                defects.append(_defect('blocking', 'pptx_corrupt_slide', loc, f'Missing parsed slide XML for `{sfile}`.', 'Regenerate slide.'))
                continue
            texts = [t.text.strip() for t in sroot.findall('.//{*}t') if t.text and t.text.strip()]
            full_text = ' '.join(texts)
            if not full_text:
                defects.append(_defect('blocking', 'pptx_empty_slide', loc, 'Slide contains no visible text.', 'Add a title and key content or remove blank slide.'))
            else:
                if PLACEHOLDER_RE.search(full_text):
                    defects.append(_defect('blocking', 'placeholder_residue', loc, 'Slide contains unfinished placeholder text (TODO/TBD/Lorem ipsum).', 'Replace all placeholder copy with verified content.'))
                words = len(full_text.split())
                if words > 220:
                    defects.append(_defect('warning', 'pptx_text_dense', loc, f'Slide is text-dense ({words} words).', 'Condense copy into concise bullets or split across two slides.'))

            min_sz = None
            for rpr in sroot.findall('.//{*}rPr'):
                sz_raw = rpr.get('sz')
                if sz_raw and sz_raw.isdigit():
                    sz_val = int(sz_raw)
                    min_sz = sz_val if min_sz is None else min(min_sz, sz_val)
            if min_sz is not None and min_sz < 1000:
                defects.append(_defect('warning', 'pptx_small_font', loc, f'Font size {min_sz / 100:.1f}pt is below 10pt legibility floor.', 'Increase body/label font size to >= 11pt.'))

            boxes = []
            shape_nodes = sroot.findall('.//{*}spTree/*')
            if len(shape_nodes) > MAX_SHAPES_PER_SLIDE:
                defects.append(_defect('warning', 'pptx_excessive_shapes', loc, f'Slide has {len(shape_nodes)} shapes (checked first {MAX_SHAPES_PER_SLIDE}).', 'Simplify slide geometry.'))
            for elem in shape_nodes[:MAX_SHAPES_PER_SLIDE]:
                tag = elem.tag.rsplit('}', 1)[-1]
                if tag not in ('sp', 'pic', 'graphicFrame'):
                    continue
                xfrm = elem.find('.//{*}xfrm')
                if xfrm is None:
                    continue
                off = xfrm.find('{*}off')
                ext = xfrm.find('{*}ext')
                if off is None or ext is None:
                    continue
                try:
                    x, y = int(off.get('x', '0')), int(off.get('y', '0'))
                    cx, cy = int(ext.get('cx', '0')), int(ext.get('cy', '0'))
                except ValueError:
                    continue
                if cx <= 0 or cy <= 0:
                    continue
                area_ratio = (cx * cy) / max(1, slide_cx * slide_cy)
                has_text = bool(''.join(elem.itertext()).strip())
                if x < -45720 or y < -45720 or (x + cx) > slide_cx + 45720 or (y + cy) > slide_cy + 45720:
                    if area_ratio < 0.90 and (has_text or tag in ('pic', 'graphicFrame')):
                        c_nv_ov = elem.find('.//{*}cNvPr')
                        ov_name = c_nv_ov.get('name', tag) if c_nv_ov is not None else tag
                        defects.append(_defect(
                            'blocking', 'pptx_canvas_overflow', loc,
                            f'Element `{ov_name}` bounding box extends outside slide canvas.',
                            'Adjust element position/width/height to fit cleanly inside slide margins.',
                        ))
                if area_ratio < 0.80 and (has_text or tag in ('pic', 'graphicFrame')):
                    c_nv = elem.find('.//{*}cNvPr')
                    sname = c_nv.get('name', tag) if c_nv is not None else tag
                    y_ink = y + cy
                    if tag == 'sp' and has_text:
                        txb = elem.find('{*}txBody')
                        if txb is not None:
                            bp = txb.find('{*}bodyPr')
                            has_autofit = bp is not None and bp.find('{*}normAutofit') is not None
                            if not has_autofit:
                                l_ins = int(bp.get('lIns', '91440')) if bp is not None and (bp.get('lIns') or '').isdigit() else 91440
                                r_ins = int(bp.get('rIns', '91440')) if bp is not None and (bp.get('rIns') or '').isdigit() else 91440
                                t_ins = int(bp.get('tIns', '45720')) if bp is not None and (bp.get('tIns') or '').isdigit() else 45720
                                usable_w = max(cx - l_ins - r_ins, 12700 * 4)
                                est_h = 0.0
                                for p_el in txb.findall('{*}p'):
                                    ptxt = ''.join(t.text or '' for t in p_el.findall('.//{*}t')).strip()
                                    if not ptxt:
                                        continue
                                    sizes = [int(r.get('sz')) for r in p_el.findall('.//{*}rPr') if (r.get('sz') or '').isdigit()]
                                    if not sizes:
                                        def_rpr = p_el.find('.//{*}defRPr')
                                        if def_rpr is not None and (def_rpr.get('sz') or '').isdigit():
                                            sizes = [int(def_rpr.get('sz'))]
                                    pt = (max(sizes) / 100.0) if sizes else 14.0
                                    pt_emu = pt * 12700.0
                                    cpl = max(1, int(usable_w / (0.60 * pt_emu)))
                                    lines = 1
                                    col = 0
                                    for word in ptxt.split():
                                        wlen = len(word)
                                        if col and col + 1 + wlen > cpl:
                                            lines += 1
                                            col = wlen
                                        else:
                                            col = wlen if not col else col + 1 + wlen
                                        while col > cpl:
                                            lines += 1
                                            col -= cpl
                                    est_h += lines * 1.32 * pt_emu
                                    ppr = p_el.find('{*}pPr')
                                    if ppr is not None:
                                        for spc_tag in ('spcBef', 'spcAft'):
                                            spc = ppr.find(f'{{*}}{spc_tag}/{{*}}spcPts')
                                            if spc is not None and (spc.get('val') or '').isdigit():
                                                est_h += (int(spc.get('val')) / 100.0) * 12700.0
                                if est_h > 0:
                                    y_ink = y + t_ins + int(est_h)
                                    if y_ink > slide_cy + 45720:
                                        defects.append(_defect(
                                            'blocking', 'pptx_text_box_overflow', loc,
                                            f'Wrapped text inside `{sname}` extends below the slide canvas bottom.',
                                            'Increase available vertical room, shorten copy, or reduce font size so text stays inside the slide.',
                                        ))
                    boxes.append((sname, x, y, x + cx, y + cy, y_ink, has_text, tag, area_ratio))

            overlap_reported = 0
            for i in range(len(boxes)):
                n1, x1a, y1a, x1b, y1b, yi1, t1, tag1, ar1 = boxes[i]
                for j in range(i + 1, len(boxes)):
                    n2, x2a, y2a, x2b, y2b, yi2, t2, tag2, ar2 = boxes[j]
                    both_text = t1 and t2
                    pic_vs_text = (
                        (tag1 in ('pic', 'graphicFrame') and ar1 < 0.65 and t2)
                        or (tag2 in ('pic', 'graphicFrame') and ar2 < 0.65 and t1)
                    )
                    if not (both_text or pic_vs_text):
                        continue
                    ix = max(0, min(x1b, x2b) - max(x1a, x2a))
                    if ix <= 0:
                        continue
                    iy = max(0, min(y1b, y2b) - max(y1a, y2a))
                    nominal_hit = False
                    nominal_pct = 0
                    if iy > 0:
                        inter = ix * iy
                        smaller = min((x1b - x1a) * (y1b - y1a), (x2b - x2a) * (y2b - y2a))
                        thresh = 0.28 if both_text else 0.15
                        if smaller > 0 and (inter / smaller) > thresh:
                            nominal_hit = True
                            nominal_pct = int(inter * 100 / smaller)
                    ink_hit = False
                    ink_pct = 0
                    if not nominal_hit and both_text:
                        iy_ink = max(0, min(yi1, yi2) - max(y1a, y2a))
                        if iy_ink > 0:
                            inter_ink = ix * iy_ink
                            smaller_ink = min(
                                (x1b - x1a) * max(1, yi1 - y1a),
                                (x2b - x2a) * max(1, yi2 - y2a),
                            )
                            if smaller_ink > 0 and (inter_ink / smaller_ink) > 0.18:
                                ink_hit = True
                                ink_pct = int(inter_ink * 100 / smaller_ink)
                    if nominal_hit or ink_hit:
                        overlap_reported += 1
                        if overlap_reported <= 6:
                            if not both_text:
                                defects.append(_defect(
                                    'blocking', 'pptx_picture_text_overlap', loc,
                                    f'Visual element `{n1}` and `{n2}` overlap ({nominal_pct}% of smaller box).',
                                    'Reduce chart/image height or reposition it cleanly above/beside overlapping text or footer.',
                                ))
                            elif nominal_hit:
                                defects.append(_defect(
                                    'blocking', 'pptx_shape_overlap', loc,
                                    f'Text shapes `{n1}` and `{n2}` overlap ({nominal_pct}% of smaller box).',
                                    'Reposition or resize overlapping text frames so content never collides.',
                                ))
                            else:
                                defects.append(_defect(
                                    'blocking', 'pptx_text_box_overflow', loc,
                                    f'Wrapped text from `{n1}` and `{n2}` collides ({ink_pct}% of rendered text area).',
                                    'Increase spacing between text boxes, shorten copy, or adjust box height/font size.',
                                ))

    if render_check:
        if not (shutil.which('soffice') and shutil.which('pdftoppm')):
            checks_skipped.append('pptx_render_check:missing_soffice_or_pdftoppm')
        else:
            with tempfile.TemporaryDirectory() as td:
                src_copy = Path(td) / 'deck.pptx'
                src_copy.write_bytes(data)
                lo_profile = (Path(td) / 'lo_profile').as_uri()
                try:
                    r1 = subprocess.run(
                        [
                            'soffice', '--headless', '--nologo', '--nodefault', '--norestore',
                            f'-env:UserInstallation={lo_profile}',
                            '--convert-to', 'pdf', '--outdir', td, str(src_copy),
                        ],
                        capture_output=True, text=True, timeout=60,
                    )
                except subprocess.TimeoutExpired:
                    defects.append(_defect('blocking', 'pptx_render_timeout', path, 'LibreOffice PDF conversion timed out after 60s.', 'Simplify complex shapes/media and retry render check.'))
                    r1 = None
                pdf_p = Path(td) / 'deck.pdf'
                if r1 is None:
                    pass
                elif r1.returncode != 0 or not pdf_p.is_file():
                    defects.append(_defect('blocking', 'pptx_render_failed', path, 'LibreOffice PDF conversion failed.', 'Fix presentation XML/fonts and retry render check.'))
                else:
                    try:
                        r2 = subprocess.run(['pdftoppm', '-png', '-r', '110', str(pdf_p), str(Path(td) / 'slide')], capture_output=True, text=True, timeout=60)
                    except subprocess.TimeoutExpired:
                        defects.append(_defect('blocking', 'pptx_render_timeout', path, 'pdftoppm image rasterization timed out after 60s.', 'Reduce slide visual complexity and retry.'))
                        r2 = None
                    if r2 is None:
                        pass
                    elif r2.returncode != 0:
                        defects.append(_defect('blocking', 'pptx_render_failed', path, 'pdftoppm image rasterization failed.', 'Inspect PDF output and retry.'))
                    else:
                        pngs = sorted(Path(td).glob('slide-*.png'))
                        metrics['rendered_pages'] = len(pngs)
                        if metrics.get('slide_count') and len(pngs) != metrics['slide_count']:
                            defects.append(_defect('blocking', 'pptx_render_page_mismatch', path, f"Rendered {len(pngs)} pages vs {metrics['slide_count']} XML slides.", 'Inspect slide layouts and re-export.'))


def _scan_xlsx_bytes(data, defects, metrics, checks_skipped, *, label='cached'):
    try:
        zf = _open_safe_zip(data)
    except (BadZipFile, ValueError) as exc:
        defects.append(_defect('blocking', 'xlsx_invalid_archive', label, f'Invalid XLSX archive: {exc}', 'Regenerate workbook using openpyxl.'))
        return False
    with zf:
        try:
            member_cache, xml_cache = _precheck_office_archive(zf)
        except Exception as exc:
            defects.append(_defect('blocking', 'xlsx_invalid_archive', label, f'Archive security pre-check failed: {exc}', 'Regenerate workbook without malformed or unsafe XML/ZIP members.'))
            return False
        names = set(member_cache.keys())
        if 'xl/workbook.xml' not in xml_cache:
            defects.append(_defect('blocking', 'xlsx_missing_workbook_xml', label, 'Missing xl/workbook.xml.', 'Export valid XLSX structure.'))
            return False
        wb_root = xml_cache['xl/workbook.xml']
        wb_rels = {}
        if 'xl/_rels/workbook.xml.rels' in xml_cache:
            try:
                wb_rels = _parse_ooxml_rels(xml_cache['xl/_rels/workbook.xml.rels'], 'xl')
            except ValueError as exc:
                code = 'xlsx_duplicate_rel_id' if str(exc).startswith('duplicate-rel-id:') else 'xlsx_excessive_rels'
                defects.append(_defect('blocking', code, 'xl/_rels/workbook.xml.rels', f'Invalid workbook relationships: {exc}', 'Ensure unique relationship IDs in workbook.xml.rels.'))
                return False

        shared = []
        if 'xl/sharedStrings.xml' in xml_cache:
            sroot = xml_cache['xl/sharedStrings.xml']
            for si in sroot.findall('.//{*}si'):
                shared.append(''.join(t.text or '' for t in si.findall('.//{*}t')))

        all_sheet_files = []
        worksheet_files = []
        sheet_names = {}
        seen_sheet_targets = set()
        sheets_el = wb_root.find('.//{*}sheets')
        if sheets_el is not None:
            sheet_nodes = sheets_el.findall('{*}sheet')
            if sheet_nodes and 'xl/_rels/workbook.xml.rels' not in xml_cache:
                defects.append(_defect('blocking', 'xlsx_missing_workbook_rels', label, 'Workbook declares sheets but lacks xl/_rels/workbook.xml.rels.', 'Export complete workbook relationships.'))
                return False
            seen_rids = set()
            for sh_ord, sh in enumerate(sheet_nodes, 1):
                rid = None
                for rel_attr in OOXML_REL_ID_ATTRS:
                    if rel_attr in sh.attrib:
                        rid = sh.attrib[rel_attr]
                        break
                if not rid:
                    defects.append(_defect('blocking', 'xlsx_missing_sheet_ref', f'sheet #{sh_ord}', 'Workbook sheet entry lacks OOXML relationships r:id attribute.', 'Rebuild workbook.xml sheet relationships.'))
                    return False
                if rid in seen_rids:
                    defects.append(_defect('blocking', 'xlsx_duplicate_sheet_ref', rid, f'Duplicate sheet relationship id `{rid}` in workbook.xml.', 'Ensure each sheet references a unique relationship.'))
                    return False
                seen_rids.add(rid)
                rel_entry = wb_rels.get(rid)
                if rel_entry is None:
                    defects.append(_defect('blocking', 'xlsx_broken_sheet_ref', rid, f'Sheet relationship `{rid}` missing from workbook.xml.rels.', 'Fix sheet relationship target in workbook.xml.rels.'))
                    return False
                sf, rtype, is_ext = rel_entry
                if is_ext or not sf or sf not in xml_cache:
                    defects.append(_defect('blocking', 'xlsx_broken_sheet_ref', rid, f'Sheet relationship `{rid}` points to external or missing target `{sf}`.', 'Ensure sheet relationship targets an internal sheet XML part.'))
                    return False
                if rtype not in OOXML_SHEET_REL_TYPES:
                    defects.append(_defect('blocking', 'xlsx_invalid_sheet_target', rid, f'Sheet relationship `{rid}` has non-sheet type `{rtype}`.', 'Use an OOXML worksheet/chartsheet relationship type.'))
                    return False
                root_local = xml_cache[sf].tag.rsplit('}', 1)[-1]
                if root_local not in ('worksheet', 'chartsheet', 'dialogsheet'):
                    defects.append(_defect('blocking', 'xlsx_invalid_sheet_target', sf, f'Sheet target `{sf}` root element `<{root_local}>` is not a valid sheet.', 'Point sheet relationship to a valid worksheet XML part.'))
                    return False
                if sf in seen_sheet_targets:
                    defects.append(_defect('blocking', 'xlsx_duplicate_sheet_ref', sf, 'Multiple workbook entries reference the same sheet XML.', 'Ensure each sheet entry maps to a unique XML file.'))
                    return False
                seen_sheet_targets.add(sf)
                all_sheet_files.append(sf)
                sheet_names[sf] = (sh.get('name') or f'sheet{sh_ord}').strip() or f'sheet{sh_ord}'
                if root_local == 'worksheet':
                    worksheet_files.append(sf)
        # Also include any additional XML parts under xl/worksheets/, xl/chartsheets/, xl/dialogsheets/
        for n in sorted(names):
            if n.startswith(('xl/worksheets/', 'xl/chartsheets/', 'xl/dialogsheets/')) and n.lower().endswith('.xml') and n not in seen_sheet_targets:
                seen_sheet_targets.add(n)
                all_sheet_files.append(n)
                if n.startswith('xl/worksheets/'):
                    worksheet_files.append(n)
        metrics['sheet_count'] = len(all_sheet_files)
        if not all_sheet_files:
            defects.append(_defect('blocking', 'xlsx_no_sheets', label, 'Workbook has 0 worksheets.', 'Add at least one populated worksheet.'))
            return False
        if len(all_sheet_files) > MAX_XLSX_SHEETS:
            checks_skipped.append(f'xlsx_sheets:exceeded_{MAX_XLSX_SHEETS}_limit:{len(all_sheet_files)}')
            defects.append(_defect('warning', 'xlsx_too_many_sheets', label, f'Workbook has {len(all_sheet_files)} sheets (scanned first {MAX_XLSX_SHEETS}).', 'Keep workbook <= 128 sheets for complete formula verification.'))

        # Parse xl/styles.xml numFmt codes for numeric display-width estimation (### truncation check).
        custom_num_fmts = {}
        xf_num_fmts = []
        if 'xl/styles.xml' in xml_cache:
            st_root = xml_cache['xl/styles.xml']
            for nf in st_root.findall('.//{*}numFmts/{*}numFmt'):
                nf_id = nf.get('numFmtId')
                if nf_id and nf_id.isdigit():
                    custom_num_fmts[int(nf_id)] = nf.get('formatCode') or ''
            for xf in st_root.findall('.//{*}cellXfs/{*}xf'):
                nf_id = xf.get('numFmtId')
                fid = int(nf_id) if (nf_id and nf_id.isdigit()) else 0
                xf_num_fmts.append((fid, custom_num_fmts.get(fid, '')))

        def _col_letters_to_idx(col_str):
            idx = 0
            for ch in col_str:
                if 'A' <= ch <= 'Z':
                    idx = idx * 26 + (ord(ch) - ord('A') + 1)
            return idx

        def _split_num_fmt_sections(fmt):
            sections = []
            buf = []
            in_quotes = False
            escaped = False
            for ch in fmt:
                if escaped:
                    buf.append(ch)
                    escaped = False
                elif ch == '\\' and not in_quotes:
                    buf.append(ch)
                    escaped = True
                elif ch == '"':
                    buf.append(ch)
                    in_quotes = not in_quotes
                elif ch == ';' and not in_quotes:
                    sections.append(''.join(buf))
                    buf = []
                else:
                    buf.append(ch)
            sections.append(''.join(buf))
            return sections

        def _select_num_fmt_section(fmt, num_val):
            if not fmt:
                return ''
            parts = _split_num_fmt_sections(fmt)
            if num_val < 0 and len(parts) >= 2:
                return parts[1]
            if num_val == 0 and len(parts) >= 3:
                return parts[2]
            return parts[0]

        def _num_fmt_scale_info(fmt_sec):
            if not fmt_sec:
                return 0, 0
            cleaned = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', '', fmt_sec)
            m_sc = re.search(r'[0#](,+)(?![0#])', cleaned)
            if not m_sc:
                return 0, 0
            m_dec = re.search(r'\.([0#]+)', cleaned)
            dec_places = len(m_dec.group(1)) if m_dec else 0
            return len(m_sc.group(1)), dec_places

        def _est_numeric_display_len(num_val, style_idx):
            fid, fmt = (0, '')
            if 0 <= style_idx < len(xf_num_fmts):
                fid, fmt = xf_num_fmts[style_idx]
            fmt_sec = _select_num_fmt_section(fmt, num_val)
            scale_pow, _dec = _num_fmt_scale_info(fmt_sec)
            disp_num = num_val / (1000 ** scale_pow) if scale_pow > 0 else num_val
            if '%' in fmt_sec or fid in (9, 10):
                dec = 1 if '.0' in fmt_sec or fid == 10 else 0
                return len(f'{abs(disp_num) * 100:.{dec}f}%') + (1 if disp_num < 0 else 0)
            is_curr = any(sym in fmt_sec for sym in ('$', '€', '£', '¥')) or fid in (5, 6, 7, 8, 41, 42, 43, 44)
            is_comma = (',' in fmt_sec) or fid in (3, 4, 37, 38, 39, 40) or is_curr
            if is_comma:
                dec = 2 if ('.00' in fmt_sec or fid in (4, 7, 8, 39, 40, 42, 44)) else (1 if '.0' in fmt_sec else 0)
                base_s = f'{abs(disp_num):,.{dec}f}'
                extra = (1 if is_curr else 0) + (2 if (disp_num < 0 and '(' in fmt_sec) else (1 if disp_num < 0 else 0))
                return len(base_s) + extra
            return len(f'{disp_num:g}')

        total_cells = 0
        formula_cells = 0
        uncached_formulas = 0
        err_reported = 0
        narrow_cols_reported = 0
        scaled_zero_reported = 0
        for sidx, sfile in enumerate(worksheet_files[:MAX_XLSX_SHEETS], 1):
            sname = sheet_names.get(sfile, f'sheet{sidx}')
            sroot = xml_cache.get(sfile)
            if sroot is None:
                defects.append(_defect('blocking', 'xlsx_corrupt_sheet', sname, f'Missing parsed XML for worksheet `{sfile}`.', 'Rebuild worksheet cleanly.'))
                return False
            # Explicit column widths (default Excel column width is 8.43 characters).
            col_widths = {}
            for col_el in sroot.findall('.//{*}cols/{*}col'):
                try:
                    cmin = int(col_el.get('min', '0'))
                    cmax = int(col_el.get('max', '0'))
                    cw = float(col_el.get('width', '0'))
                except ValueError:
                    continue
                if cmin >= 1 and cmax >= cmin and cw > 0:
                    for ci in range(cmin, min(cmax, cmin + 256) + 1):
                        col_widths[ci] = cw
            # Cells inside horizontal merges (>=2 cols) span wider than one column; skip narrow-col check on them.
            h_merged_anchors = set()
            for mc in sroot.findall('.//{*}mergeCells/{*}mergeCell'):
                mref = mc.get('ref', '')
                if ':' in mref:
                    a_ref, b_ref = mref.split(':', 1)
                    a_col = ''.join(ch for ch in a_ref if ch.isalpha())
                    b_col = ''.join(ch for ch in b_ref if ch.isalpha())
                    if a_col and b_col and a_col != b_col:
                        h_merged_anchors.add(a_ref)

            worst_narrow_by_col = {}
            for c in sroot.findall('.//{*}c'):
                total_cells += 1
                ref = c.get('r', '?')
                ctype = c.get('t', '')
                f_el = c.find('{*}f')
                v_el = c.find('{*}v')
                val_txt = ''
                if f_el is not None:
                    formula_cells += 1
                    if v_el is None or not (v_el.text or '').strip():
                        uncached_formulas += 1
                if ctype == 's' and v_el is not None and (v_el.text or '').isdigit():
                    si_i = int(v_el.text)
                    val_txt = shared[si_i] if 0 <= si_i < len(shared) else ''
                elif ctype == 'inlineStr':
                    val_txt = ''.join(t.text or '' for t in c.findall('.//{*}t'))
                elif v_el is not None and v_el.text:
                    val_txt = v_el.text.strip()
                if ctype == 'e' or val_txt in XLSX_ERROR_TOKENS or val_txt.startswith('Err:'):
                    err_reported += 1
                    if err_reported <= 10:
                        defects.append(_defect(
                            'blocking', 'xlsx_formula_error', f'{sname}!{ref}',
                            f'Cell evaluated to Excel error `{val_txt or "#ERR"}` ({label}).',
                            'Fix formula references, zero-division guards, or named ranges and recalculate.',
                        ))
                elif val_txt and PLACEHOLDER_RE.search(val_txt):
                    defects.append(_defect('warning', 'placeholder_residue', f'{sname}!{ref}', f'Placeholder text `{val_txt[:60]}` found.', 'Replace placeholder with real values.'))
                elif ctype in ('', 'n') and val_txt and ref not in h_merged_anchors:
                    try:
                        num_v = float(val_txt)
                    except ValueError:
                        num_v = None
                    if num_v is not None and math.isfinite(num_v):
                        s_raw = c.get('s', '')
                        st_i = int(s_raw) if s_raw.isdigit() else -1
                        if abs(num_v) >= 1.0 and 0 <= st_i < len(xf_num_fmts):
                            fmt_sec = _select_num_fmt_section(xf_num_fmts[st_i][1] or '', num_v)
                            sc_pow, dec_places = _num_fmt_scale_info(fmt_sec)
                            if sc_pow > 0:
                                zero_thresh = 0.5 * (10 ** (-min(dec_places, 6)))
                                if (abs(num_v) / (1000 ** sc_pow)) < zero_thresh:
                                    if scaled_zero_reported < 6:
                                        scaled_zero_reported += 1
                                        defects.append(_defect(
                                            'blocking', 'xlsx_scaled_to_zero_format', f'{sname}!{ref}',
                                            f'Cell value {num_v:g} on `{sname}` is divided by 10^{3 * sc_pow} by scaling format `{fmt_sec}` and displays as zero.',
                                            'Either remove trailing scaling commas from the number format (e.g. use `$#,##0.0"M"` for values already in millions) or store full unscaled numeric amounts.',
                                        ))
                        col_letters = ''.join(ch for ch in ref if ch.isalpha()).upper()
                        col_i = _col_letters_to_idx(col_letters)
                        if col_i >= 1:
                            disp_len = _est_numeric_display_len(num_v, st_i)
                            cw = col_widths.get(col_i, 8.43)
                            if disp_len >= 5 and cw < disp_len + 0.5:
                                prev = worst_narrow_by_col.get(col_letters)
                                if prev is None or disp_len > prev[1]:
                                    worst_narrow_by_col[col_letters] = (ref, disp_len, cw)
            for col_letters, (sample_ref, disp_len, cw) in sorted(worst_narrow_by_col.items()):
                narrow_cols_reported += 1
                if narrow_cols_reported <= 8:
                    rec_w = max(int(disp_len) + 4, 15)
                    defects.append(_defect(
                        'blocking', 'xlsx_column_truncation_hashes', f'{sname}!{sample_ref}',
                        f'Column {col_letters} on `{sname}` (width {cw:.1f}) is too narrow for formatted numeric value (~{disp_len} chars), causing `###` display truncation.',
                        f'Widen column {col_letters} on `{sname}` to at least {rec_w}.',
                    ))
        if label == 'cached':
            def _parse_a1_ref(formula_txt):
                if not formula_txt or '!' not in formula_txt:
                    return None
                sh_part, rng_part = formula_txt.rsplit('!', 1)
                sh_name = sh_part.strip().strip("'")
                rng = rng_part.replace('$', '').strip()
                m_rng = re.fullmatch(r'([A-Z]+)([0-9]+)(?::([A-Z]+)([0-9]+))?', rng)
                if not m_rng:
                    return None
                c1 = _col_letters_to_idx(m_rng.group(1))
                r1 = int(m_rng.group(2))
                c2 = _col_letters_to_idx(m_rng.group(3)) if m_rng.group(3) else c1
                r2 = int(m_rng.group(4)) if m_rng.group(4) else r1
                if c2 < c1 or r2 < r1:
                    return None
                return sh_name, c1, r1, c2, r2

            for cfile in sorted(n for n in xml_cache if n.startswith('xl/charts/chart') and n.endswith('.xml')):
                croot = xml_cache[cfile]
                series_nodes = croot.findall('.//{*}ser')
                unnamed = [ser for ser in series_nodes if ser.find('{*}tx') is None]
                if unnamed:
                    defects.append(_defect(
                        'blocking', 'xlsx_chart_missing_series_title', cfile,
                        f'{len(unnamed)} chart series in `{cfile}` lack explicit titles (`<c:tx>`), producing generic `Row N`/`Series N` legends.',
                        'Set `titles_from_data=True` or assign explicit `Series.title` labels (and only include intended data rows in the chart Reference).',
                    ))
                for s_i, ser in enumerate(series_nodes, 1):
                    cat_f = ser.find('.//{*}cat//{*}f')
                    val_f = ser.find('.//{*}val//{*}f')
                    tx_f = ser.find('.//{*}tx//{*}f')
                    val_ref = _parse_a1_ref((val_f.text or '').strip()) if val_f is not None else None
                    if cat_f is not None and val_ref is not None:
                        cat_ref = _parse_a1_ref((cat_f.text or '').strip())
                        if cat_ref is not None:
                            c_cnt = (cat_ref[3] - cat_ref[1] + 1) * (cat_ref[4] - cat_ref[2] + 1)
                            v_cnt = (val_ref[3] - val_ref[1] + 1) * (val_ref[4] - val_ref[2] + 1)
                            if c_cnt != v_cnt:
                                defects.append(_defect(
                                    'blocking', 'xlsx_chart_range_mismatch', f'{cfile}:ser{s_i}',
                                    f'Chart series #{s_i} category range `{(cat_f.text or "").strip()}` ({c_cnt} cells) does not match value range `{(val_f.text or "").strip()}` ({v_cnt} cells).',
                                    'Ensure `Reference(ws, ...)` spans matching row/column counts for categories and values (and set `from_rows` appropriately).',
                                ))
                    if tx_f is not None and val_ref is not None:
                        tx_ref = _parse_a1_ref((tx_f.text or '').strip())
                        if tx_ref is not None and tx_ref[0] == val_ref[0] and tx_ref[1] == tx_ref[3] and tx_ref[2] == tx_ref[4]:
                            tx_col, tx_row = tx_ref[1], tx_ref[2]
                            v_c1, v_r1, v_c2, v_r2 = val_ref[1], val_ref[2], val_ref[3], val_ref[4]
                            misaligned = (
                                (v_r1 == v_r2 and v_c2 > v_c1 and tx_row != v_r1)
                                or (v_c1 == v_c2 and v_r2 > v_r1 and tx_col != v_c1)
                            )
                            if misaligned:
                                defects.append(_defect(
                                    'blocking', 'xlsx_chart_title_data_misaligned', f'{cfile}:ser{s_i}',
                                    f'Chart series #{s_i} title cell `{(tx_f.text or "").strip()}` does not align with value range `{(val_f.text or "").strip()}`.',
                                    'Bind each series title cell to the exact row/column of its plotted values so legends never mislabel financial metrics.',
                                ))
        metrics['cell_count'] = total_cells
        metrics['formula_count'] = formula_cells
        if total_cells == 0:
            defects.append(_defect('blocking', 'xlsx_empty_workbook', label, 'Workbook contains 0 populated cells.', 'Populate tables and formulas before publishing.'))
        if uncached_formulas > 0 and label == 'cached':
            metrics['uncached_formula_count'] = uncached_formulas
            defects.append(_defect('warning', 'xlsx_uncached_formula', label, f'{uncached_formulas} formula cells lack cached values.', 'Recalculate via LibreOffice or evaluate formula outputs if available.'))
    return True


def _verify_xlsx(data, path, render_check, defects, metrics, checks_skipped):
    archive_ok = _scan_xlsx_bytes(data, defects, metrics, checks_skipped, label='cached')
    has_soffice = bool(shutil.which('soffice'))
    auto_recalc = archive_ok and metrics.get('uncached_formula_count', 0) > 0 and has_soffice
    if (render_check and archive_ok) or auto_recalc:
        if not has_soffice:
            checks_skipped.append('xlsx_recalc:missing_soffice')
        else:
            with tempfile.TemporaryDirectory() as td:
                src_copy = Path(td) / 'book.xlsx'
                src_copy.write_bytes(data)
                lo_profile = (Path(td) / 'lo_profile').as_uri()
                try:
                    r = subprocess.run(
                        [
                            'soffice', '--headless', '--nologo', '--nodefault', '--norestore',
                            f'-env:UserInstallation={lo_profile}',
                            '--convert-to', 'xlsx', '--outdir', str(Path(td) / 'out'), str(src_copy),
                        ],
                        capture_output=True, text=True, timeout=60,
                    )
                except subprocess.TimeoutExpired:
                    defects.append(_defect('blocking', 'xlsx_recalc_timeout', path, 'LibreOffice workbook recalculation timed out after 60s.', 'Simplify circular or heavy workbook formulas and retry.'))
                    r = None
                recalc = Path(td) / 'out' / 'book.xlsx'
                if r is None:
                    pass
                elif r.returncode != 0 or not recalc.is_file():
                    defects.append(_defect('blocking', 'xlsx_recalc_failed', path, 'LibreOffice workbook recalculation failed.', 'Fix workbook structure and retry.'))
                else:
                    metrics['libreoffice_recalculated'] = True
                    _scan_xlsx_bytes(recalc.read_bytes(), defects, metrics, checks_skipped, label='recalculated')


def _verify_docx(data, path, defects, metrics):
    try:
        zf = _open_safe_zip(data)
    except (BadZipFile, ValueError) as exc:
        defects.append(_defect('blocking', 'docx_invalid_archive', path, f'Invalid DOCX archive: {exc}', 'Regenerate using python-docx.'))
        return
    with zf:
        try:
            _member_cache, xml_cache = _precheck_office_archive(zf)
        except Exception as exc:
            defects.append(_defect('blocking', 'docx_corrupt_xml', path, f'Archive security pre-check failed: {exc}', 'Regenerate document without malformed or unsafe XML/ZIP members.'))
            return
        if 'word/document.xml' not in xml_cache:
            defects.append(_defect('blocking', 'docx_missing_document_xml', path, 'Missing word/document.xml.', 'Export valid DOCX structure.'))
            return
        root = xml_cache['word/document.xml']
        full_text = ' '.join(t.text.strip() for t in root.findall('.//{*}t') if t.text and t.text.strip())
        words = len(full_text.split())
        metrics['word_count'] = words
        metrics['char_count'] = len(full_text)
        if not full_text:
            defects.append(_defect('blocking', 'docx_empty_document', path, 'Document contains no text.', 'Add document sections and content.'))
            return
        if PLACEHOLDER_RE.search(full_text):
            defects.append(_defect('blocking', 'placeholder_residue', 'word/document.xml', 'Document contains unfinished placeholder text (TODO/TBD/Lorem ipsum).', 'Replace placeholders with verified prose.'))
        for tidx, tbl in enumerate(root.findall('.//{*}tbl'), 1):
            cells = tbl.findall('.//{*}tc')
            if len(cells) >= 4:
                empty_c = sum(1 for c in cells if not ''.join(c.itertext()).strip())
                if empty_c / len(cells) > 0.60:
                    defects.append(_defect('warning', 'docx_sparse_table', f'table {tidx}', f'{empty_c}/{len(cells)} cells are empty.', 'Fill missing cells or remove extraneous columns/rows.'))


class _HtmlInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.in_script = False
        self.script_type = ''
        self.script_buf = []
        self.scripts = []
        self.titles = []
        self.text_len = 0
        self.tags = set()
        self.external_cdns = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        self.tags.add(t)
        amap = dict(attrs)
        for attr in ('src', 'href'):
            val = amap.get(attr) or ''
            if CDN_HOST_RE.search(val):
                self.external_cdns.append(val[:160])
        if t == 'title':
            self.in_title = True
        elif t == 'script':
            self.in_script = True
            self.script_type = (amap.get('type') or '').strip().lower()
            self.script_buf = []
            start_tag_txt = self.get_starttag_text() or ''
            self.script_start_line = self.getpos()[0] + start_tag_txt.count('\n')

    def handle_endtag(self, tag):
        t = tag.lower()
        if t == 'title':
            self.in_title = False
        elif t == 'script' and self.in_script:
            self.in_script = False
            raw_code = ''.join(self.script_buf)
            code = raw_code.strip()
            if code and self.script_type in ('', 'text/javascript', 'application/javascript', 'module'):
                leading_nl = raw_code[:len(raw_code) - len(raw_code.lstrip())].count('\n')
                start_line = getattr(self, 'script_start_line', 1) + leading_nl
                self.scripts.append((self.script_type == 'module', code, start_line))

    def handle_data(self, data):
        if self.in_title:
            self.titles.append(data.strip())
        elif self.in_script:
            self.script_buf.append(data)
        else:
            self.text_len += len(data.strip())


def _resolve_working_node():
    node_bin = shutil.which('node')
    if not node_bin:
        return None
    try:
        probe = subprocess.run([node_bin, '--version'], capture_output=True, text=True, timeout=5)
        return node_bin if probe.returncode == 0 else None
    except Exception:
        return None


def _verify_html(data, path, defects, metrics, checks_skipped):
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        defects.append(_defect('blocking', 'html_invalid_utf8', path, 'HTML file is not valid UTF-8.', 'Save file with UTF-8 encoding.'))
        return
    insp = _HtmlInspector()
    try:
        insp.feed(text)
        insp.close()
    except Exception as exc:
        defects.append(_defect('blocking', 'html_parse_error', path, f'HTML parse failed: {exc}', 'Fix malformed HTML markup.'))
        return
    metrics['visible_text_chars'] = insp.text_len
    metrics['inline_script_count'] = len(insp.scripts)
    if insp.in_script:
        defects.append(_defect('blocking', 'html_unclosed_script', path, 'Unclosed <script> tag detected (possible truncation).', 'Complete and close all <script> tags cleanly.'))
    if not any(insp.titles):
        defects.append(_defect('warning', 'html_missing_title', path, 'Missing or empty <title> element.', 'Add a descriptive <title> inside <head>.'))
    if insp.text_len == 0 and not ({'canvas', 'svg', 'img'} & insp.tags):
        defects.append(_defect('blocking', 'html_empty_body', path, 'HTML page contains no visible text or graphics.', 'Render content inside <body>.'))
    if PLACEHOLDER_RE.search(text):
        defects.append(_defect('warning', 'placeholder_residue', path, 'HTML contains placeholder text (TODO/TBD/Lorem ipsum).', 'Replace placeholder text with real content.'))
    if insp.external_cdns:
        metrics['external_cdn_count'] = len(insp.external_cdns)
        defects.append(_defect('warning', 'html_external_cdn_dependency', path, f'References {len(insp.external_cdns)} external CDN asset(s) which may fail offline.', 'Inline CSS/JS or use local self-contained assets.'))
    if insp.scripts:
        node_bin = _resolve_working_node()
        if not node_bin:
            checks_skipped.append('html_inline_js_syntax:missing_node')
        else:
            if len(insp.scripts) > MAX_INLINE_SCRIPTS:
                checks_skipped.append(f'html_inline_js_syntax:exceeded_{MAX_INLINE_SCRIPTS}_scripts')
            with tempfile.TemporaryDirectory() as td:
                for idx, (is_mod, code, start_line) in enumerate(insp.scripts[:MAX_INLINE_SCRIPTS], 1):
                    ext = '.mjs' if is_mod else '.js'
                    sp = Path(td) / f'inline_{idx}{ext}'
                    sp.write_text(code, encoding='utf-8')
                    try:
                        proc = subprocess.run([node_bin, '--check', str(sp)], capture_output=True, text=True, timeout=10)
                    except subprocess.TimeoutExpired:
                        defects.append(_defect('blocking', 'html_inline_js_syntax_error', f'<script #{idx}> (starts HTML line {start_line})', 'Node syntax check timed out.', 'Simplify inline script and re-verify.'))
                        continue
                    if proc.returncode != 0:
                        err = (proc.stderr or proc.stdout or 'SyntaxError').strip()[:300]
                        m_ln = re.search(rf'inline_{idx}{re.escape(ext)}:(\d+)', err)
                        loc = (
                            f'<script #{idx}> (HTML line {start_line + int(m_ln.group(1)) - 1})'
                            if m_ln
                            else f'<script #{idx}> (starts HTML line {start_line})'
                        )
                        defects.append(_defect('blocking', 'html_inline_js_syntax_error', loc, f'Inline JS syntax error: {err}', 'Fix JavaScript syntax error at the indicated HTML line and re-verify.'))


def _verify_csv(data, path, defects, metrics):
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        defects.append(_defect('blocking', 'csv_invalid_utf8', path, 'CSV is not valid UTF-8.', 'Re-save CSV as UTF-8.'))
        return
    delim = '\t' if path.lower().endswith('.tsv') else ','
    rows = list(csv.reader(StringIO(text), delimiter=delim))
    if not rows or not any(c.strip() for c in rows[0]):
        defects.append(_defect('blocking', 'csv_empty', path, 'CSV has no header row.', 'Write a valid header and data rows.'))
        return
    header = [c.strip() for c in rows[0]]
    metrics['columns'] = len(header)
    metrics['rows'] = max(0, len(rows) - 1)
    if len(set(header)) != len(header):
        defects.append(_defect('blocking', 'csv_duplicate_header', path, 'CSV contains duplicate column headers.', 'Ensure every column name is unique.'))
    if len(rows) < 2:
        defects.append(_defect('blocking', 'csv_no_data_rows', path, 'CSV contains header only and 0 data rows.', 'Populate data rows.'))
        return
    ragged = [i for i, r in enumerate(rows[1:], 2) if len(r) != len(header)]
    if ragged:
        defects.append(_defect('blocking', 'csv_ragged_row', f'lines {ragged[:5]}', f'{len(ragged)} row(s) do not match header width ({len(header)}).', 'Fix quoting/delimiters so every row has uniform column count.'))


def _verify_json(data, path, defects, metrics):
    try:
        doc = json.loads(data.decode('utf-8'), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    except Exception as exc:
        defects.append(_defect('blocking', 'json_invalid', path, f'Invalid JSON: {exc}', 'Fix JSON syntax or NaN/Infinity literals.'))
        return
    if isinstance(doc, dict):
        metrics['top_level_keys'] = len(doc)
        if not doc:
            defects.append(_defect('warning', 'json_empty', path, 'JSON object is empty.', 'Populate expected fields.'))
    elif isinstance(doc, list):
        metrics['item_count'] = len(doc)
        if not doc:
            defects.append(_defect('warning', 'json_empty', path, 'JSON array is empty.', 'Populate expected items.'))


def _read_regular_file_checked(parent_fd, fname, max_bytes):
    st = os.stat(fname, dir_fd=parent_fd, follow_symlinks=False)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        raise ValueError('not-regular')
    if st.st_size > max_bytes:
        raise ValueError('file-too-large')
    before = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    ffd = os.open(fname, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent_fd)
    with os.fdopen(ffd, 'rb') as fh:
        finfo = os.fstat(ffd)
        if not stat.S_ISREG(finfo.st_mode) or finfo.st_nlink != 1 or (finfo.st_dev, finfo.st_ino) != before[:2]:
            raise ValueError('source-changed')
        data = fh.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError('file-too-large')
    after = os.stat(fname, dir_fd=parent_fd, follow_symlinks=False)
    if (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns) != before or len(data) != before[2]:
        raise ValueError('source-changed')
    return data


def _verify_markdown(data, path, parent_fd, defects, metrics):
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        defects.append(_defect('blocking', 'md_invalid_utf8', path, 'File is not valid UTF-8.', 'Save as UTF-8.'))
        return
    lines = text.splitlines()
    metrics['lines'] = len(lines)
    metrics['chars'] = len(text)
    if not text.strip():
        defects.append(_defect('blocking', 'md_empty', path, 'Document is empty.', 'Write complete report content.'))
        return
    fences = sum(1 for ln in lines if ln.strip().startswith('```'))
    if fences % 2 != 0:
        defects.append(_defect('blocking', 'md_unclosed_fence', path, 'Unclosed fenced code block (```).', 'Close all fenced code blocks properly.'))
    if PLACEHOLDER_RE.search(text):
        defects.append(_defect('blocking', 'placeholder_residue', path, 'Document contains unfinished placeholders (TODO/TBD/Lorem ipsum).', 'Replace placeholders with verified content.'))
    try:
        sraw = _read_regular_file_checked(parent_fd, 'sources.json', 2 * 1024 * 1024)
        sources = json.loads(sraw.decode('utf-8'))
        if isinstance(sources, list):
            known_ids = {str(s.get('source_id')) for s in sources if isinstance(s, dict) and s.get('source_id')}
            stripped = re.sub(r'```[\s\S]*?```', '', text)
            stripped = re.sub(r'`[^`]+`', '', stripped)
            stripped = re.sub(r'!?\[[^\]]*\]\([^)]*\)', '', stripped)
            cited = set(re.findall(r'\[([A-Za-z][A-Za-z0-9_-]{0,31})\]', stripped)) - {'x', 'X'}
            unknown = sorted(cited - known_ids)
            if unknown:
                defects.append(_defect('blocking', 'md_unregistered_citation', path, f'Citations not in sources.json: {unknown[:8]}.', 'Register all cited identifiers in sources.json or fix citation IDs.'))
    except (OSError, ValueError, UnicodeDecodeError):
        pass


def _verify_code(data, path, defects, metrics, checks_skipped):
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        defects.append(_defect('blocking', 'code_invalid_utf8', path, 'Source file is not valid UTF-8.', 'Save as UTF-8.'))
        return
    low = path.lower()
    metrics['lines'] = len(text.splitlines())
    if low.endswith('.py'):
        try:
            ast.parse(text, filename=path)
        except SyntaxError as exc:
            defects.append(_defect('blocking', 'code_syntax_error', f'line {exc.lineno}', f'Python SyntaxError: {exc.msg}', 'Fix syntax error and re-verify.'))
    elif low.endswith(('.js', '.mjs', '.cjs')):
        node_bin = _resolve_working_node()
        if not node_bin:
            checks_skipped.append('js_syntax:missing_node')
        else:
            with tempfile.TemporaryDirectory() as td:
                fp = Path(td) / Path(path).name
                fp.write_text(text, encoding='utf-8')
                try:
                    proc = subprocess.run([node_bin, '--check', str(fp)], capture_output=True, text=True, timeout=10)
                except subprocess.TimeoutExpired:
                    defects.append(_defect('blocking', 'code_syntax_error', path, 'Node syntax check timed out.', 'Simplify file and re-verify.'))
                    return
                if proc.returncode != 0:
                    defects.append(_defect('blocking', 'code_syntax_error', path, (proc.stderr or 'SyntaxError').strip()[:300], 'Fix JS syntax error.'))
    elif low.endswith('.sh'):
        if not shutil.which('sh'):
            checks_skipped.append('sh_syntax:missing_sh')
        else:
            with tempfile.TemporaryDirectory() as td:
                fp = Path(td) / 'script.sh'
                fp.write_text(text, encoding='utf-8')
                try:
                    proc = subprocess.run(['sh', '-n', str(fp)], capture_output=True, text=True, timeout=10)
                except subprocess.TimeoutExpired:
                    defects.append(_defect('blocking', 'code_syntax_error', path, 'Shell syntax check timed out.', 'Simplify script and re-verify.'))
                    return
                if proc.returncode != 0:
                    defects.append(_defect('blocking', 'code_syntax_error', path, (proc.stderr or 'SyntaxError').strip()[:300], 'Fix shell syntax error.'))


def verify_artifact(req, root='/mnt/user-data'):
    path = req['path']
    render_check = bool(req.get('render_check', False))
    if not isinstance(path, str) or not path.startswith('/mnt/user-data/'):
        raise ValueError('invalid-path')
    parts = path[len('/mnt/user-data/'):].split('/')
    if len(parts) < 2 or any(p in ('', '.', '..') for p in parts) or parts[0] not in ('workspace', 'outputs', 'uploads'):
        raise ValueError('invalid-path')

    with ExitStack() as stack:
        top = os.open(root, DIRECTORY)
        stack.callback(os.close, top)
        fcntl.flock(top, fcntl.LOCK_SH)
        parent = top
        for part in parts[:-1]:
            fd = os.open(part, DIRECTORY, dir_fd=parent)
            stack.callback(os.close, fd)
            parent = fd
        fname = parts[-1]
        data = _read_regular_file_checked(parent, fname, MAX_FILE_BYTES)

        sha = hashlib.sha256(data).hexdigest()
        fver = 'fv_' + sha[:12]
        defects = []
        checks_skipped = []
        metrics = {'size_bytes': len(data)}
        previews = []
        low = fname.lower()
        unsupported = False

        if len(data) == 0:
            fmt = low.rsplit('.', 1)[-1] if '.' in low else 'empty'
            defects.append(_defect('blocking', 'artifact_empty_file', path, 'File is 0 bytes.', 'Generate complete non-empty file content.'))
        elif low.endswith('.pptx'):
            fmt = 'pptx'
            _verify_pptx(data, path, render_check, defects, metrics, previews, checks_skipped)
        elif low.endswith('.xlsx'):
            fmt = 'xlsx'
            _verify_xlsx(data, path, render_check, defects, metrics, checks_skipped)
        elif low.endswith('.docx'):
            fmt = 'docx'
            _verify_docx(data, path, defects, metrics)
        elif low.endswith(('.html', '.htm')):
            fmt = 'html'
            _verify_html(data, path, defects, metrics, checks_skipped)
        elif low.endswith(('.csv', '.tsv')):
            fmt = 'csv'
            _verify_csv(data, path, defects, metrics)
        elif low.endswith('.json'):
            fmt = 'json'
            _verify_json(data, path, defects, metrics)
        elif low.endswith(('.md', '.markdown', '.txt')):
            fmt = 'markdown'
            _verify_markdown(data, path, parent, defects, metrics)
        elif low.endswith(('.py', '.js', '.mjs', '.cjs', '.sh')):
            fmt = 'code'
            _verify_code(data, path, defects, metrics, checks_skipped)
        else:
            fmt = 'unsupported'
            unsupported = True

        blocking_n = sum(1 for d in defects if d['severity'] == 'blocking')
        warning_n = sum(1 for d in defects if d['severity'] == 'warning')
        if blocking_n > 0:
            v_status = 'failed'
        elif unsupported:
            v_status = 'unsupported'
        elif checks_skipped:
            v_status = 'skipped'
        else:
            v_status = 'passed'
        return {
            'ok': True,
            'path': path,
            'sha256': sha,
            'file_version': fver,
            'size': len(data),
            'format': fmt,
            'verification_status': v_status,
            'validation_passed': v_status == 'passed',
            'checks_skipped': checks_skipped,
            'defect_count': len(defects),
            'blocking_defect_count': blocking_n,
            'warning_defect_count': warning_n,
            'defects': defects[:24],
            'metrics': metrics,
            'preview_images': previews[:12],
        }


if __name__ == '__main__':
    try:
        print(json.dumps(verify_artifact(json.loads(base64.b64decode(sys.argv[1])))))
    except FileNotFoundError:
        print(json.dumps({'ok': False, 'error': 'sandbox-verify-not-found'}))
    except (OSError, UnicodeError, RecursionError):
        print(json.dumps({'ok': False, 'error': 'sandbox-verify-inaccessible'}))
    except ValueError as err:
        print(json.dumps({'ok': False, 'error': 'sandbox-verify-' + str(err)}))
