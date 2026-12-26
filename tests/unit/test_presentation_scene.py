"""Comprehensive unit, security & HTTP integration tests for Wave 2A PPTX Presentation Scene & Player."""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
from typing import Optional
import unittest
from unittest import mock
import zipfile

from veronica.preview_contract import (
    OfficeEngineConfig,
    TenantPreviewPolicy,
    can_access_presentation_scene,
)
from veronica.preview_formats import extract_office_document_pages
from veronica.preview_http_router import (
    dispatch_preview_http_request,
    dispatch_public_share_http_request,
)
from veronica.preview_presentation_scene import (
    MAX_CENTRAL_DIR_BYTES,
    MAX_XML_DEPTH,
    MAX_ZIP_MEMBERS,
    PresentationSceneError,
    extract_presentation_scene,
)
from veronica.preview_service import PreviewForbiddenError, PreviewService
from veronica.preview_share_service import PreviewShareService


def _build_rich_pptx(
    *,
    include_external_rel: bool = False,
    include_unsupported: bool = False,
    utf16_xxe_slide: Optional[str] = None,
) -> bytes:
    """Build a realistic OOXML PPTX with out-of-order sldIdLst, hidden slide, transitions,
    p:timing click steps, group shapes, internal slide-jump hotspots, notes, and optional features.

    Slide order in `p:sldIdLst` (deliberately NOT numeric filename order!):
      1. slide3.xml (Visible page 1): Cover, `fade` transition, 2 click steps + withEffect, jump to slide2 (page 2) + jump to hidden slide1 (must be dropped!)
      2. slide1.xml (HIDDEN `show="0"`): Secret internal slide with confidential notes
      3. slide2.xml (Visible page 2): Agenda, `push` transition (`dir="l"`, `spd="fast"`), grouped shape animation, nextslide jump
      4. slide4.xml (Visible page 3): Morph slide (`mc:AlternateContent` `p159:morph` + `p14:dur="850"`), notes, optional unsupported features
    """
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
            '</Relationships>',
        )

        # Presentation XML: 16:9 (12192000 x 6858000 EMU), sldIdLst order: rId3 -> rId1 -> rId2 -> rId4
        zf.writestr(
            'ppt/presentation.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<p:sldSz cx="12192000" cy="6858000"/>'
            '<p:sldIdLst>'
            '<p:sldId id="301" r:id="rId3"/>'
            '<p:sldId id="302" r:id="rId1"/>'
            '<p:sldId id="303" r:id="rId2"/>'
            '<p:sldId id="304" r:id="rId4"/>'
            '</p:sldIdLst>'
            '</p:presentation>',
        )
        pres_rels_extra = (
            '<Relationship Id="rIdExt" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
            'Target="https://evil.example/exfil" TargetMode="External"/>'
            if include_external_rel
            else ''
        )
        zf.writestr(
            'ppt/_rels/presentation.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide3.xml"/>'
            '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide4.xml"/>'
            f'{pres_rels_extra}'
            '</Relationships>',
        )

        # Slide 3 (Visible page 1): fade transition, 2 click steps (step 1 has entr + withEffect emph), slide-jump hotspots
        slide3_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<p:cSld><p:spTree>'
            '<p:sp><p:nvSpPr><p:cNvPr id="10" name="Title 1"/><p:nvPr><p:ph type="ctrTitle"/></p:nvPr></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="1219200" y="685800"/><a:ext cx="9753600" cy="1371600"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:t>Executive Summary</a:t></a:r></a:p></p:txBody></p:sp>'
            '<p:sp><p:nvSpPr><p:cNvPr id="11" name="Bullet 1"/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="1219200" y="2743200"/><a:ext cx="6096000" cy="1371600"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:t>Q4 Revenue +42%</a:t></a:r></a:p></p:txBody></p:sp>'
            '<p:sp><p:nvSpPr><p:cNvPr id="12" name="Jump To Agenda">'
            '<a:hlinkClick r:id="rIdJump2" action="ppaction://hlinksldjump"/>'
            '</p:cNvPr><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="1219200" y="5486400"/><a:ext cx="2438400" cy="685800"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:t>Jump to Agenda</a:t></a:r></a:p></p:txBody></p:sp>'
            '<p:sp><p:nvSpPr><p:cNvPr id="13" name="Jump To Hidden">'
            '<a:hlinkClick r:id="rIdJumpHidden" action="ppaction://hlinksldjump"/>'
            '</p:cNvPr><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="4876800" y="5486400"/><a:ext cx="2438400" cy="685800"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:t>Hidden Shortcut</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld>'
            '<p:transition spd="med"><p:fade/></p:transition>'
            '<p:timing><p:tnLst><p:par><p:cTn id="1" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1"><p:cTn id="2" nodeType="mainSeq"><p:childTnLst>'
            '<p:par><p:cTn id="3" nodeType="clickEffect" presetClass="entr" presetID="10" presetSubtype="0" dur="500">'
            '<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            '<p:childTnLst><p:set><p:cBhvr><p:cTn id="4" dur="500"/><p:tgtEl><p:spTgt spid="11"/></p:tgtEl></p:cBhvr></p:set></p:childTnLst>'
            '</p:cTn></p:par>'
            '<p:par><p:cTn id="5" nodeType="withEffect" presetClass="emph" presetID="26" presetSubtype="0" dur="400">'
            '<p:stCondLst><p:cond delay="100"/></p:stCondLst>'
            '<p:childTnLst><p:animScale><p:cBhvr><p:cTn id="6" dur="400"/><p:tgtEl><p:spTgt spid="10"/></p:tgtEl></p:cBhvr></p:animScale></p:childTnLst>'
            '</p:cTn></p:par>'
            '<p:par><p:cTn id="7" nodeType="clickEffect" presetClass="exit" presetID="2" presetSubtype="4" dur="350">'
            '<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
            '<p:childTnLst><p:set><p:cBhvr><p:cTn id="8" dur="350"/><p:tgtEl><p:spTgt spid="11"/></p:tgtEl></p:cBhvr></p:set></p:childTnLst>'
            '</p:cTn></p:par>'
            '</p:childTnLst></p:cTn></p:seq>'
            '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'
            '</p:sld>'
        )
        zf.writestr('ppt/slides/slide3.xml', slide3_xml)
        zf.writestr(
            'ppt/slides/_rels/slide3.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rIdNotes3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide3.xml"/>'
            '<Relationship Id="rIdJump2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slide2.xml"/>'
            '<Relationship Id="rIdJumpHidden" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slide1.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'ppt/notesSlides/notesSlide3.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes"/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
            '<p:txBody><a:p><a:r><a:t>CONFIDENTIAL INTERNAL SPEAKER NOTES</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld></p:notes>',
        )

        # Slide 1 (HIDDEN show="0")
        slide1_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld show="0" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            '<p:txBody><a:p><a:r><a:t>SECRET HIDDEN SLIDE</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld></p:sld>'
        )
        if utf16_xxe_slide == 'le':
            payload = (
                '<?xml version="1.0" encoding="UTF-16"?>'
                '<!DOCTYPE p:sld [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>'
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree/></p:cSld></p:sld>'
            ).encode('utf-16')
            zf.writestr('ppt/slides/slide1.xml', payload)
        elif utf16_xxe_slide == 'be':
            payload = b'\xfe\xff' + (
                '<?xml version="1.0" encoding="UTF-16BE"?>'
                '<!ENTITY boom "123">'
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>'
            ).encode('utf-16-be')
            zf.writestr('ppt/slides/slide1.xml', payload)
        else:
            zf.writestr('ppt/slides/slide1.xml', slide1_xml)

        # Slide 2 (Visible page 2): push transition, grouped shape coordinate transform, nextslide jump
        slide2_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree>'
            '<p:sp><p:nvSpPr><p:cNvPr id="20" name="Title"/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            '<p:txBody><a:p><a:r><a:t>Agenda Overview</a:t></a:r></a:p></p:txBody></p:sp>'
            '<p:grpSp>'
            '<p:nvGrpSpPr><p:cNvPr id="21" name="CardGroup"/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm>'
            '<a:off x="1219200" y="1371600"/><a:ext cx="6096000" cy="3429000"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="6096000" cy="3429000"/>'
            '</a:xfrm></p:grpSpPr>'
            '<p:sp><p:nvSpPr><p:cNvPr id="22" name="NestedCard">'
            '<a:hlinkClick action="ppaction://hlinkshowjump?jump=nextslide"/>'
            '</p:cNvPr><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="609600" y="342900"/><a:ext cx="2438400" cy="1371600"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:t>Next Section</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:grpSp>'
            '</p:spTree></p:cSld>'
            '<p:transition spd="fast"><p:push dir="l"/></p:transition>'
            '<p:timing><p:tnLst><p:par><p:cTn id="1" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq><p:cTn id="2" nodeType="mainSeq"><p:childTnLst>'
            '<p:par><p:cTn id="3" nodeType="clickEffect" presetClass="entr" presetID="2" dur="450">'
            '<p:childTnLst><p:set><p:cBhvr><p:cTn id="4"/><p:tgtEl><p:spTgt spid="22"/></p:tgtEl></p:cBhvr></p:set></p:childTnLst>'
            '</p:cTn></p:par>'
            '</p:childTnLst></p:cTn></p:seq>'
            '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'
            '</p:sld>'
        )
        zf.writestr('ppt/slides/slide2.xml', slide2_xml)

        # Slide 4 (Visible page 3): mc:AlternateContent p159:morph + optional unsupported features
        extra_slide4_nodes = ''
        if include_unsupported:
            extra_slide4_nodes = (
                '<p:sp><p:nvSpPr><p:cNvPr id="41" name="Video"/><p:nvPr><a:videoFile r:link="rIdVid"/></p:nvPr></p:nvSpPr>'
                '<p:txBody><a:p><a:r><a:t>Demo Video</a:t></a:r></a:p></p:txBody></p:sp>'
                '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="42" name="OleObj"/><p:nvPr/></p:nvGraphicFramePr>'
                '<p:oleObj name="ExcelChart"/></p:graphicFrame>'
            )
            zf.writestr('ppt/media/model.glb', b'glTF-binary-stub')
            zf.writestr('ppt/vbaProject.bin', b'vba-stub')
        slide4_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
            'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" '
            'xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<p:cSld><p:spTree>'
            '<p:sp><p:nvSpPr><p:cNvPr id="40" name="Title"/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            '<p:txBody><a:p><a:r><a:t>Morph Closing</a:t></a:r></a:p></p:txBody></p:sp>'
            f'{extra_slide4_nodes}'
            '</p:spTree></p:cSld>'
            '<mc:AlternateContent>'
            '<mc:Choice Requires="p159"><p:transition p14:dur="850"><p159:morph option="byObject"/></p:transition></mc:Choice>'
            '<mc:Fallback><p:transition spd="med"><p:fade/></p:transition></mc:Fallback>'
            '</mc:AlternateContent>'
            '</p:sld>'
        )
        zf.writestr('ppt/slides/slide4.xml', slide4_xml)

    return buf.getvalue()


class PresentationSceneExtractorTests(unittest.TestCase):
    def test_authoritative_order_hidden_transitions_timing_hotspots_notes_and_unsupported(self) -> None:
        raw = _build_rich_pptx(include_unsupported=True)
        scene = extract_presentation_scene(raw, max_pages=10, public_projection=False)

        self.assertEqual(scene['schema_version'], 1)
        self.assertEqual(scene['slide_width_emu'], 12192000)
        self.assertEqual(scene['slide_height_emu'], 6858000)
        self.assertAlmostEqual(scene['aspect_ratio'], 1.7778, places=3)
        # 4 slides total in sldIdLst, 1 hidden -> 3 visible slides!
        self.assertEqual(scene['slide_count'], 3)
        self.assertEqual(scene['total_visible_slides'], 3)
        self.assertEqual(scene['hidden_slide_count'], 1)
        self.assertFalse(scene['truncated'])
        self.assertFalse(scene['public_projection'])

        # Authoritative p:sldIdLst ordering (slide3 -> [slide1 hidden] -> slide2 -> slide4)
        titles = [s['title'] for s in scene['slides']]
        self.assertEqual(titles, ['Executive Summary', 'Agenda Overview', 'Morph Closing'])
        self.assertEqual([s['page'] for s in scene['slides']], [1, 2, 3])

        # Slide 1: fade transition, speaker notes, 2 click steps (step 1 has 2 effects), verified hotspot to page 2 ONLY
        s1 = scene['slides'][0]
        self.assertEqual(s1['notes'], 'CONFIDENTIAL INTERNAL SPEAKER NOTES')
        self.assertEqual(s1['transition'], {'kind': 'fade', 'duration_ms': 600, 'direction': ''})
        self.assertEqual(len(s1['steps']), 2)
        self.assertEqual(len(s1['steps'][0]['effects']), 2)
        self.assertEqual(s1['steps'][0]['effects'][0]['preset_class'], 'entrance')
        self.assertEqual(s1['steps'][0]['effects'][0]['kind'], 'fade')
        self.assertEqual(s1['steps'][0]['effects'][0]['box_pct'], {'x': 10.0, 'y': 40.0, 'w': 50.0, 'h': 20.0})
        self.assertEqual(s1['steps'][0]['effects'][1]['preset_class'], 'emphasis')
        self.assertEqual(s1['steps'][0]['effects'][1]['trigger'], 'with_previous')
        self.assertEqual(s1['steps'][0]['effects'][1]['delay_ms'], 100)
        self.assertEqual(s1['steps'][1]['effects'][0]['preset_class'], 'exit')
        self.assertEqual(s1['steps'][1]['effects'][0]['kind'], 'fly_out')
        # Hotspot pointing to hidden slide1 MUST be dropped; hotspot pointing to slide2 resolves to visible page 2!
        self.assertEqual(len(s1['hotspots']), 1)
        self.assertEqual(s1['hotspots'][0]['kind'], 'slide_jump')
        self.assertEqual(s1['hotspots'][0]['target_page'], 2)
        self.assertEqual(s1['hotspots'][0]['box_pct'], {'x': 10.0, 'y': 80.0, 'w': 20.0, 'h': 10.0})

        # Slide 2: push left fast + nested group transform geometry + nextslide hotspot -> page 3
        s2 = scene['slides'][1]
        self.assertEqual(s2['transition'], {'kind': 'push', 'duration_ms': 350, 'direction': 'left'})
        self.assertEqual(len(s2['steps']), 1)
        # Group offset (10%, 20%) + child offset (5%, 5%) = (15%, 25%), ext (20%, 20%)
        self.assertEqual(s2['steps'][0]['effects'][0]['box_pct'], {'x': 15.0, 'y': 25.0, 'w': 20.0, 'h': 20.0})
        self.assertEqual(len(s2['hotspots']), 1)
        self.assertEqual(s2['hotspots'][0]['target_page'], 3)

        # Slide 3: mc:AlternateContent p159:morph + p14:dur="850"
        s3 = scene['slides'][2]
        self.assertEqual(s3['transition'], {'kind': 'morph', 'duration_ms': 850, 'direction': ''})

        # Unsupported feature detection
        for feat in ('3d_model', 'vba_macro', 'embedded_video', 'ole_object'):
            self.assertIn(feat, scene['unsupported_features'])

    def test_public_projection_strips_notes_omits_hidden_and_clamps_max_pages(self) -> None:
        raw = _build_rich_pptx(include_unsupported=False)
        pub = extract_presentation_scene(raw, max_pages=1, public_projection=True)
        self.assertTrue(pub['public_projection'])
        self.assertTrue(pub['truncated'])
        self.assertEqual(pub['slide_count'], 1)
        self.assertNotIn('hidden_slide_count', pub)
        self.assertEqual(len(pub['slides']), 1)
        s1 = pub['slides'][0]
        # Notes stripped completely!
        self.assertEqual(s1['notes'], '')
        # Hotspot targeting page 2 exceeds max_pages=1 -> dropped!
        self.assertEqual(s1['hotspots'], [])
        # Hidden slide text never leaks anywhere in serialized JSON
        dumped = json.dumps(pub)
        self.assertNotIn('CONFIDENTIAL INTERNAL SPEAKER NOTES', dumped)
        self.assertNotIn('SECRET HIDDEN SLIDE', dumped)

    def test_pre_zipfile_eocd_and_zip64_bomb_rejected_before_zipfile(self) -> None:
        # 1. Craft fake EOCD claiming 5,000 members (> MAX_ZIP_MEMBERS=2000)
        eocd_many = b'PK\x03\x04' + b'\x00' * 30 + struct.pack(
            '<4sHHHHIIH', b'PK\x05\x06', 0, 0, MAX_ZIP_MEMBERS + 10, MAX_ZIP_MEMBERS + 10, 100, 4, 0
        )
        with mock.patch('veronica.preview_presentation_scene.ZipFile') as m_zf:
            with self.assertRaises(PresentationSceneError) as ctx:
                extract_presentation_scene(eocd_many)
            self.assertEqual(ctx.exception.code, 'pptx-zip-member-limit-exceeded')
            m_zf.assert_not_called()

        # 2. Craft fake EOCD claiming 8 MiB central directory (> MAX_CENTRAL_DIR_BYTES=4 MiB)
        eocd_big_cd = b'PK\x03\x04' + b'\x00' * 30 + struct.pack(
            '<4sHHHHIIH', b'PK\x05\x06', 0, 0, 10, 10, MAX_CENTRAL_DIR_BYTES + 1024, 4, 0
        )
        with mock.patch('veronica.preview_presentation_scene.ZipFile') as m_zf:
            with self.assertRaises(PresentationSceneError) as ctx:
                extract_presentation_scene(eocd_big_cd)
            self.assertEqual(ctx.exception.code, 'pptx-zip-cd-size-limit-exceeded')
            m_zf.assert_not_called()

        # 3. Craft fake ZIP64 EOCD claiming 50,000 members
        z64_offset = 4
        z64_eocd = struct.pack(
            '<4sQHHIIQQQQ',
            b'PK\x06\x06',
            44,      # remaining record size
            45, 45,  # version made/needed
            0, 0,    # disk numbers
            50_000,  # entries on disk
            50_000,  # total entries
            1024,    # cd_size
            4,       # cd_offset
        )
        z64_loc = struct.pack('<4sIQI', b'PK\x06\x07', 0, z64_offset, 1)
        eocd32 = struct.pack('<4sHHHHIIH', b'PK\x05\x06', 0, 0, 0xFFFF, 0xFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0)
        z64_bomb = b'PK\x03\x04' + z64_eocd + z64_loc + eocd32
        with mock.patch('veronica.preview_presentation_scene.ZipFile') as m_zf:
            with self.assertRaises(PresentationSceneError) as ctx:
                extract_presentation_scene(z64_bomb)
            self.assertEqual(ctx.exception.code, 'pptx-zip-member-limit-exceeded')
            m_zf.assert_not_called()

    def test_utf16_doctype_and_entity_xxe_rejected(self) -> None:
        for endian in ('le', 'be'):
            raw = _build_rich_pptx(utf16_xxe_slide=endian)
            with self.assertRaises(PresentationSceneError) as ctx:
                extract_presentation_scene(raw)
            self.assertEqual(ctx.exception.code, 'pptx-unsafe-xml-doctype-or-entity')
            self.assertEqual(ctx.exception.status_code, 403)

    def test_xml_depth_budget_enforced(self) -> None:
        buf = io.BytesIO()
        deep_open = ''.join('<a>' for _ in range(MAX_XML_DEPTH + 5))
        deep_close = ''.join('</a>' for _ in range(MAX_XML_DEPTH + 5))
        with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('ppt/presentation.xml', f'<?xml version="1.0" encoding="UTF-8"?>{deep_open}{deep_close}')
        with self.assertRaises(PresentationSceneError) as ctx:
            extract_presentation_scene(buf.getvalue())
        self.assertEqual(ctx.exception.code, 'pptx-xml-depth-exceeded')

    def test_external_relationships_stay_blocked_in_scene_and_preview_formats(self) -> None:
        raw = _build_rich_pptx(include_external_rel=True)
        with self.assertRaises(PresentationSceneError) as ctx:
            extract_presentation_scene(raw)
        self.assertEqual(ctx.exception.code, 'pptx-external-relationship-rejected')
        self.assertEqual(ctx.exception.status_code, 403)

        # Ensure preview_formats.py's existing rejection is NOT weakened
        with self.assertRaises(ValueError):
            extract_office_document_pages(raw, 'pptx')

    def test_contract_helper_can_access_presentation_scene(self) -> None:
        ok, reason = can_access_presentation_scene(
            fmt='pptx', scan_outcome='passed', truncated=False, allowed_actions={'render': True}, allow_fallback_to_pages=True
        )
        self.assertTrue(ok)
        self.assertIsNone(reason)

        for kwargs in (
            dict(fmt='docx', scan_outcome='passed', truncated=False, allowed_actions={'render': True}),
            dict(fmt='pptx', scan_outcome='failed', truncated=False, allowed_actions={'render': True}),
            dict(fmt='pptx', scan_outcome='passed', truncated=True, allowed_actions={'render': True}),
            dict(fmt='pptx', scan_outcome='passed', truncated=False, allowed_actions={'render': False}),
            dict(fmt='pptx', scan_outcome='passed', truncated=False, allowed_actions={'render': True}, allow_fallback_to_pages=False),
        ):
            ok2, _ = can_access_presentation_scene(**kwargs)
            self.assertFalse(ok2)


class PresentationSceneServiceAndShareTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix='veronica_wave2a_test_')
        self.root = Path(self._tmp.name)
        self.files: dict[str, tuple[bytes, str]] = {}

        def _sandbox_resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int):
            item = self.files.get(path)
            if item is None:
                raise FileNotFoundError(path)
            raw, vtok = item
            return {
                'raw_bytes': raw[:max_bytes],
                'version_token': vtok,
                'declared_mime': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
                'truncated': len(raw) > max_bytes,
            }

        self.svc = PreviewService(
            self.root,
            sandbox_resolver=_sandbox_resolver,
        )
        self.share_svc = PreviewShareService(self.svc)
        self.svc._session_erasure_listeners.append(
            lambda tid, sid, reason: self.share_svc.cascade_revoke_for_session(tenant_id=tid, session_id=sid, reason=reason)
        )

    def tearDown(self) -> None:
        self.svc.close()
        self._tmp.cleanup()

    def test_workspace_scene_caching_file_isolation_fail_closed_and_bp03r2_erasure(self) -> None:
        pptx_a = _build_rich_pptx(include_unsupported=False)
        # Create second distinct deck in the same session scope
        pptx_b = _build_rich_pptx(include_unsupported=False)
        self.files['/mnt/user-data/workspace/deck-a.pptx'] = (pptx_a, 'sbx:v1_aaaaaaaa')
        self.files['/mnt/user-data/workspace/deck-b.pptx'] = (pptx_b, 'sbx:v1_aaaaaaaa')

        desc_a = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess1', 'path': '/mnt/user-data/workspace/deck-a.pptx'},
        )
        self.assertTrue(str(desc_a.get('presentation_scene_url') or '').endswith('/presentation-scene'))

        desc_b = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess1', 'path': '/mnt/user-data/workspace/deck-b.pptx'},
        )

        # First call extracts and caches; second call hits cache (extractor NOT called again!)
        with mock.patch(
            'veronica.preview_service.extract_presentation_scene',
            wraps=extract_presentation_scene,
        ) as m_extract:
            scene_a1 = self.svc.get_presentation_scene(
                tenant_id='t1', principal_id='alice', descriptor_id=desc_a['descriptor_id']
            )
            scene_a2 = self.svc.get_presentation_scene(
                tenant_id='t1', principal_id='alice', descriptor_id=desc_a['descriptor_id']
            )
            self.assertEqual(m_extract.call_count, 1)
            self.assertEqual(scene_a1, scene_a2)
            self.assertEqual(scene_a1['slides'][0]['notes'], 'CONFIDENTIAL INTERNAL SPEAKER NOTES')

            # Different file in same scope (even with identical bytes & mock version_token!) gets its OWN cache key
            scene_b = self.svc.get_presentation_scene(
                tenant_id='t1', principal_id='alice', descriptor_id=desc_b['descriptor_id']
            )
            self.assertEqual(m_extract.call_count, 2)
            self.assertEqual(scene_b['slide_count'], 3)

        # BP03R2 erasure invalidates cached scenes and blocks all access
        erasure = self.svc.erase_session_previews(
            tenant_id='t1', session_id='sess1', actor_principal_id='alice', reason='gdpr-erase'
        )
        self.assertEqual(erasure['state'], 'verified_erased')
        with self.assertRaises(PreviewForbiddenError):
            self.svc.get_presentation_scene(
                tenant_id='t1', principal_id='alice', descriptor_id=desc_a['descriptor_id']
            )

    def test_office_fail_closed_policy_blocks_presentation_scene(self) -> None:
        pptx_raw = _build_rich_pptx(include_unsupported=False)
        self.files['/mnt/user-data/workspace/locked.pptx'] = (pptx_raw, 'sbx:v1_locked01')
        pol = TenantPreviewPolicy.default().to_dict()
        pol['office_engine'] = OfficeEngineConfig(
            provider='collabora_wopi',
            endpoint_url='https://office.example.com',
            fallback_policy='fail_closed',
        ).to_dict()
        self.svc.put_preview_policy(tenant_id='t1', principal_id='admin', payload={'policy': pol})

        desc = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess2', 'path': '/mnt/user-data/workspace/locked.pptx'},
        )
        self.assertFalse(desc['allow_fallback_to_pages'])
        self.assertIsNone(desc.get('presentation_scene_url'))
        with self.assertRaises(PreviewForbiddenError):
            self.svc.get_presentation_scene(
                tenant_id='t1', principal_id='alice', descriptor_id=desc['descriptor_id']
            )

    def test_public_share_presentation_scene_http_strips_notes_hides_office_session_and_sets_no_store(self) -> None:
        pptx_raw = _build_rich_pptx(include_unsupported=False)
        self.files['/mnt/user-data/workspace/shared.pptx'] = (pptx_raw, 'sbx:v1_shared01')

        # Enable external + public link sharing on tenant policy (and configure remote Office engine to verify P0-01!)
        pol = TenantPreviewPolicy.default().to_dict()
        pol['allow_external_share'] = True
        pol['allow_public_link_share'] = True
        pol['office_engine'] = OfficeEngineConfig(
            provider='collabora_wopi',
            endpoint_url='https://office.example.com',
            fallback_policy='fallback_to_minimal',
        ).to_dict()
        self.svc.put_preview_policy(tenant_id='t1', principal_id='admin', payload={'policy': pol})

        created = self.share_svc.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'session_id': 'sess3',
                'title': 'Public Deck',
                'visibility': 'public_link',
                'items': [{'kind': 'sandbox_file', 'session_id': 'sess3', 'path': '/mnt/user-data/workspace/shared.pptx'}],
            },
        )
        tok = created['share_token']

        # Build lightweight runtime shim for preview_http_router dispatch
        class _FakeRuntime:
            def __init__(self, preview_service, preview_share_service):
                self.preview_service = preview_service
                self.preview_share_service = preview_share_service

            def _enforce_tenant_lifecycle(self, tenant_id, is_write=False):
                return None

            def _effective_tenant_rbac(self, tenant_id):
                return None

        rt = _FakeRuntime(self.svc, self.share_svc)

        # 1. Public share view
        res_view = dispatch_public_share_http_request(
            rt,
            method='GET',
            path=f'/v1/public/shares/{tok}',
            headers={'X-Veronica-Share-Access': 'public'},
            raw_body=b'',
        )
        assert res_view is not None
        self.assertEqual(res_view.status_code, 200)
        view_doc = json.loads(res_view.body.decode('utf-8'))
        item_id = view_doc['items'][0]['item_id']

        # 2. Shared descriptor MUST expose presentation_scene_url and NEVER expose office_session_url (P0-01!)
        res_desc = dispatch_public_share_http_request(
            rt,
            method='GET',
            path=f'/v1/public/shares/{tok}/items/{item_id}/descriptor',
            headers={'X-Veronica-Share-Access': 'public'},
            raw_body=b'',
        )
        assert res_desc is not None
        self.assertEqual(res_desc.status_code, 200)
        desc_doc = json.loads(res_desc.body.decode('utf-8'))
        self.assertEqual(desc_doc.get('presentation_scene_url'), f'/api/share/{tok}/items/{item_id}/presentation-scene')
        self.assertIsNone(desc_doc.get('office_session_url'))
        self.assertNotIn('office_session_url', desc_doc)

        # 3. Shared presentation-scene endpoint MUST strip notes, omit hidden slides, and set Cache-Control: no-store, private
        res_scene = dispatch_public_share_http_request(
            rt,
            method='GET',
            path=f'/v1/public/shares/{tok}/items/{item_id}/presentation-scene',
            headers={'X-Veronica-Share-Access': 'public'},
            raw_body=b'',
        )
        assert res_scene is not None
        self.assertEqual(res_scene.status_code, 200)
        hdrs = {k.lower(): v.lower() for k, v in res_scene.headers}
        self.assertIn('private', hdrs.get('cache-control', ''))
        self.assertIn('no-store', hdrs.get('cache-control', ''))
        scene_doc = json.loads(res_scene.body.decode('utf-8'))
        self.assertTrue(scene_doc['public_projection'])
        self.assertEqual(scene_doc['slide_count'], 3)
        self.assertNotIn('hidden_slide_count', scene_doc)
        for sl in scene_doc['slides']:
            self.assertEqual(sl['notes'], '')
        self.assertNotIn('CONFIDENTIAL INTERNAL SPEAKER NOTES', res_scene.body.decode('utf-8'))
        self.assertNotIn('SECRET HIDDEN SLIDE', res_scene.body.decode('utf-8'))

        # 4. Workspace HTTP route returns full notes + Cache-Control: no-store, private
        ws_desc = self.svc.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'sandbox_file', 'session_id': 'sess3', 'path': '/mnt/user-data/workspace/shared.pptx'},
        )
        res_ws = dispatch_preview_http_request(
            rt,
            method='GET',
            path=f'/v1/tenants/t1/preview/descriptors/{ws_desc["descriptor_id"]}/presentation-scene',
            headers={},
            raw_body=b'',
            caller_tenant='t1',
            caller_principal='alice',
        )
        assert res_ws is not None
        self.assertEqual(res_ws.status_code, 200)
        ws_hdrs = {k.lower(): v.lower() for k, v in res_ws.headers}
        self.assertIn('private', ws_hdrs.get('cache-control', ''))
        self.assertIn('no-store', ws_hdrs.get('cache-control', ''))
        ws_scene = json.loads(res_ws.body.decode('utf-8'))
        self.assertFalse(ws_scene['public_projection'])
        self.assertEqual(ws_scene['slides'][0]['notes'], 'CONFIDENTIAL INTERNAL SPEAKER NOTES')


if __name__ == '__main__':
    unittest.main()
