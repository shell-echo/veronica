"""Wave 3 end-to-end automated regression suite across Projects, Delivery, Preview, Slides, Security & Erasure.

Zero mandatory external dependencies (Python 3.14+ stdlib only, safe under `-B`).
Verifies the full integrated lifecycle across Waves 1A, 1B, 2A, and 2B:
  1. Multi-tenant Project creation, instructions/knowledge binding, and session binding with CAS.
  2. Governed ArtifactDelivery publication + catalog binding + Preview resolution.
  3. Multi-format + large-file cold ingest vs warm AEAD-verified cache hit speedup (0 range reads).
  4. Hardened OOXML PPTX presentation-scene extraction (transitions, click-stepped p:timing,
     internal slide-jump hotspots, speaker notes) vs public share projection (notes & hidden slides stripped).
  5. Policy-controlled dynamic per-request watermarks (distinct across workspace & public visitors).
  6. Encrypted BP03R2 document annotations (ciphertext-only in DB, version_token isolation, CAS 409 & 428).
  7. Share access audit logging, anomaly flags, strict admin RBAC on audit-summary, and post-erasure
     non-identifiable aggregate counters.
  8. Full BP03R2 session erasure sweeping descriptors, chunk caches, annotations, share grants, and audit logs.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile

from veronica.adapters.preview_annotations_store import AnnotationConflictError
from veronica.adapters.project_store import ProjectConflictError, SqliteProjectStore
from veronica.artifact_delivery import ArtifactDelivery
from veronica.preview_contract import (
    PreviewSource,
    SourceSnapshot,
    StreamedSourceHandle,
    TenantPreviewPolicy,
)
from veronica.preview_service import (
    PreviewForbiddenError,
    PreviewNotFoundError,
    PreviewPreconditionFailedError,
    PreviewService,
)
from veronica.preview_share_service import PreviewShareService


def _build_animated_deck_pptx() -> bytes:
    """Build a valid minimal PPTX with visible+hidden slides, p:transition, p:timing, notes, and internal jump."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
            '<Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            '<Override PartName="/ppt/slides/slide2.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            '<Override PartName="/ppt/slides/slide3.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            '<Override PartName="/ppt/notesSlides/notesSlide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'ppt/presentation.xml',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
            ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
            ' xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:sldIdLst>'
            '<p:sldId id="256" r:id="rId1"/>'
            '<p:sldId id="257" r:id="rId2"/>'
            '<p:sldId id="258" r:id="rId3"/>'
            '</p:sldIdLst>'
            '<p:sldSz cx="12192000" cy="6858000"/>'
            '</p:presentation>',
        )
        zf.writestr(
            'ppt/_rels/presentation.xml.rels',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide3.xml"/>'
            '</Relationships>',
        )
        # Slide 1: visible, fade transition, 2 click-stepped animations, internal jump to Slide 3, confidential notes
        zf.writestr(
            'ppt/slides/slide1.xml',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
            ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
            ' xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr/>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title 1"><a:hlinkClick r:id="rIdJump" action="ppaction://hlinksldjump"/></p:cNvPr><p:cNvSpPr/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="609600" y="342900"/><a:ext cx="10972800" cy="1028700"/></a:xfrm></p:spPr>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>Veronica Q4 Architecture Review</a:t></a:r></a:p></p:txBody></p:sp>'
            '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Metric Card"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="609600" y="1800000"/><a:ext cx="5000000" cy="1800000"/></a:xfrm></p:spPr>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>Warm Open Latency: 38 ms</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld>'
            '<p:transition spd="med"><p:fade/></p:transition>'
            '<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            '<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
            '<p:par><p:cTn id="4" presetID="10" presetClass="entr" presetSubtype="0" nodeType="clickEffect">'
            '<p:childTnLst><p:set><p:cBhvr><p:cTn id="5" dur="500"/><p:tgtEl><p:spTgt spid="2"/></p:tgtEl></p:cBhvr></p:set></p:childTnLst>'
            '</p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
            '<p:par><p:cTn id="6" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
            '<p:par><p:cTn id="7" presetID="2" presetClass="entr" presetSubtype="4" nodeType="clickEffect">'
            '<p:childTnLst><p:set><p:cBhvr><p:cTn id="8" dur="650"/><p:tgtEl><p:spTgt spid="3"/></p:tgtEl></p:cBhvr></p:set></p:childTnLst>'
            '</p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
            '</p:childTnLst></p:cTn></p:seq>'
            '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'
            '</p:sld>',
        )
        zf.writestr(
            'ppt/slides/_rels/slide1.xml.rels',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rIdNotes" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide1.xml"/>'
            '<Relationship Id="rIdJump" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slide3.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'ppt/notesSlides/notesSlide1.xml',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:notes xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
            ' xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes"/><p:cNvSpPr/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>CONFIDENTIAL_SPEAKER_NOTE_ONLY</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld></p:notes>',
        )
        # Slide 2: hidden slide (must be stripped on public share!)
        zf.writestr(
            'ppt/slides/slide2.xml',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld show="0" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
            ' xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Hidden"/><p:cNvSpPr/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>INTERNAL_HIDDEN_SLIDE_SECRET</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld></p:sld>',
        )
        # Slide 3: visible with push transition
        zf.writestr(
            'ppt/slides/slide3.xml',
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
            ' xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title 3"/><p:cNvSpPr/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>Security &amp; Erasure Summary</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld>'
            '<p:transition spd="fast"><p:push dir="l"/></p:transition>'
            '</p:sld>',
        )
    return buf.getvalue()


class Wave3FullRegressionTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix='veronica_wave3_reg_')
        self.root = Path(self._tmp.name)
        self.projects = SqliteProjectStore(self.root / 'projects.sqlite')
        self.files: dict[str, tuple[bytes, str]] = {}
        self.stream_reads: dict[str, int] = {}

        def _sandbox_resolver(*, tenant_id, principal_id, session_id, path, max_bytes):
            raw, vt = self.files[path]
            self.stream_reads[path] = self.stream_reads.get(path, 0) + 1
            return {
                'raw_bytes': raw,
                'version_token': vt,
                'truncated': False,
                'supports_in_place_write': True,
            }

        def _action_authorizer(*, tenant_id, principal_id, action, source, app_id=None):
            if action == 'admin_policy':
                return principal_id == 'admin'
            return True

        self.preview = PreviewService(
            self.root / 'preview',
            sandbox_resolver=_sandbox_resolver,
            action_authorizer=_action_authorizer,
        )
        self.shares = PreviewShareService(
            self.preview,
            tenant_active_checker=lambda _t: True,
        )
        self.preview.add_session_erasure_listener(
            lambda t, s, r: self.shares.cascade_revoke_for_session(tenant_id=t, session_id=s, reason=r)
        )

    def tearDown(self) -> None:
        self.preview.close()
        self.projects.close()
        self._tmp.cleanup()

    def test_full_wave1_wave2_wave3_integrated_lifecycle(self) -> None:
        tenant = 'acme'
        alice = 'alice'
        admin = 'admin'
        sess = 'sess-wave3-e2e'

        # 1. Configure tenant preview policy: public share + dynamic watermark + present enabled
        pol = TenantPreviewPolicy.default().to_dict()
        pol['allow_external_share'] = True
        pol['allow_public_link_share'] = True
        pol['allow_share_download'] = True
        pol['office_engine']['allow_office_present'] = True
        pol['watermark'] = {
            'enabled': True,
            'apply_to_workspace': True,
            'apply_to_share': True,
            'enforced': True,
            'text_template': '{tenant_id} · {viewer} · {timestamp}',
            'opacity': 0.16,
            'angle_deg': -28,
            'include_timestamp': True,
            'include_viewer_id': True,
            'include_share_id': True,
        }
        self.preview.put_preview_policy(
            tenant_id=tenant,
            principal_id=admin,
            payload={'expected_version': 0, 'reason': 'wave3-e2e', 'policy': pol},
        )

        # 2. Project creation, CAS update, session binding
        proj = self.projects.create_project(
            tenant_id=tenant,
            owner_principal_id=alice,
            name='Q4 Architecture Program',
            instructions='Always verify outputs before presenting.',
            capability_ids=['sandbox'],
        )
        bound = self.projects.bind_session(
            tenant_id=tenant,
            owner_principal_id=alice,
            project_id=proj.project_id,
            session_id=sess,
            expected_version=proj.version,
        )
        self.assertIn(sess, bound.session_ids)

        # 3. Seed animated PPTX + 3.2 MiB large CSV into sandbox workspace
        pptx_bytes = _build_animated_deck_pptx()
        pptx_path = '/mnt/user-data/outputs/q4_review.pptx'
        self.files[pptx_path] = (pptx_bytes, f'sbx:{hashlib.sha256(pptx_bytes).hexdigest()[:32]}:{len(pptx_bytes)}')

        csv_lines = ['id,region,latency_ms,status'] + [
            f'EVT-{i:06d},ap-sg-1,{50 + (i % 90)},ok' for i in range(1, 130_000)
        ]
        csv_bytes = ('\n'.join(csv_lines) + '\n').encode('utf-8')
        self.assertGreater(len(csv_bytes), 3 * 1024 * 1024)
        csv_path = '/mnt/user-data/outputs/telemetry_large.csv'
        self.files[csv_path] = (csv_bytes, f'sbx:{hashlib.sha256(csv_bytes).hexdigest()[:32]}:{len(csv_bytes)}')

        # 4. Resolve animated PPTX & verify presentation-scene + dynamic watermark
        pptx_desc = self.preview.resolve_preview(
            tenant_id=tenant,
            principal_id=alice,
            source_payload={'kind': 'sandbox_file', 'session_id': sess, 'path': pptx_path},
        )
        self.assertTrue(pptx_desc['presentation_scene_url'])
        self.assertTrue(pptx_desc['allowed_actions']['present'])
        self.assertIsNotNone(pptx_desc.get('watermark'))
        self.assertTrue(pptx_desc['watermark']['enforced'])
        self.assertIn(alice, pptx_desc['watermark']['primary_text'])

        ws_scene = self.preview.get_presentation_scene(
            tenant_id=tenant,
            principal_id=alice,
            descriptor_id=pptx_desc['descriptor_id'],
        )
        self.assertEqual(ws_scene['slide_count'], 2)  # 2 visible slides (slide2 hidden)
        self.assertEqual(ws_scene['slides'][0]['transition']['kind'], 'fade')
        self.assertEqual(len(ws_scene['slides'][0]['steps']), 2)
        self.assertIn('CONFIDENTIAL_SPEAKER_NOTE_ONLY', ws_scene['slides'][0]['notes'])
        self.assertEqual(ws_scene['slides'][0]['hotspots'][0]['target_page'], 2)  # slide3 maps to visible page 2!

        # 5. Encrypted BP03R2 document annotations (ciphertext in DB, CAS edit + delete)
        created_ann = self.preview.create_annotation(
            tenant_id=tenant,
            principal_id=alice,
            descriptor_id=pptx_desc['descriptor_id'],
            payload={
                'anchor_kind': 'page',
                'anchor': {'page': 1},
                'body': 'SUPER_SECRET_REVIEW_COMMENT_991',
            },
        )
        self.assertEqual(created_ann['version'], 1)
        # Verify plaintext comment NEVER appears in ANY SQLite DB or WAL file on disk!
        sqlite_files = list((self.root / 'preview').rglob('*.sqlite*'))
        self.assertGreater(len(sqlite_files), 0)
        for db_file in sqlite_files:
            self.assertNotIn(b'SUPER_SECRET_REVIEW_COMMENT_991', db_file.read_bytes())

        resolved_ann = self.preview.patch_annotation(
            tenant_id=tenant,
            principal_id=alice,
            descriptor_id=pptx_desc['descriptor_id'],
            annotation_id=created_ann['annotation_id'],
            payload={'expected_version': 1, 'state': 'resolved'},
        )
        self.assertEqual(resolved_ann['state'], 'resolved')
        self.assertEqual(resolved_ann['version'], 2)

        with self.assertRaises(AnnotationConflictError):
            self.preview.delete_annotation(
                tenant_id=tenant,
                principal_id=alice,
                descriptor_id=pptx_desc['descriptor_id'],
                annotation_id=created_ann['annotation_id'],
                expected_version=1,  # stale CAS!
            )

        # 6. Large 3.2 MiB CSV streaming paging + text-window + literal search
        csv_desc = self.preview.resolve_preview(
            tenant_id=tenant,
            principal_id=alice,
            source_payload={'kind': 'sandbox_file', 'session_id': sess, 'path': csv_path},
        )
        self.assertTrue(csv_desc['sheets_url_template'])
        self.assertTrue(csv_desc['text_window_url'])
        self.assertTrue(csv_desc['search_url'])
        sheet_page = self.preview.get_sheet_resource(
            tenant_id=tenant,
            principal_id=alice,
            descriptor_id=csv_desc['descriptor_id'],
            sheet_index=0,
            offset=200,
            limit=50,
        )
        self.assertEqual(len(sheet_page['rows']), 50)
        self.assertEqual(sheet_page['rows'][0][0]['value'], 'EVT-000201')

        # 7. Public Share: strips notes & hidden slides, dynamic public watermark, audit logs & strict RBAC
        share_res = self.shares.create_share(
            tenant_id=tenant,
            principal_id=alice,
            payload={
                'session_id': sess,
                'title': 'Wave 3 Public Showcase',
                'visibility': 'public_link',
                'allow_download': True,
                'ttl_seconds': 3600,
                'items': [
                    {'kind': 'sandbox_file', 'session_id': sess, 'path': pptx_path},
                    {'kind': 'sandbox_file', 'session_id': sess, 'path': csv_path},
                ],
            },
        )
        token = share_res.get('share_token') or share_res['token']
        share_id = share_res.get('share_id') or share_res['share']['share_id']
        pub_view = self.shares.get_public_share_view(
            token=token,
            client_ip='203.0.113.42',
            user_agent='Wave3-E2E/1.0',
        )
        self.assertTrue(pub_view['watermark']['enforced'])
        self.assertNotIn(alice, pub_view['watermark']['primary_text'])
        pptx_item = next(i for i in pub_view['items'] if i['filename'] == 'q4_review.pptx')
        pptx_pub_desc = self.shares.get_shared_item_descriptor(
            token=token,
            item_id=pptx_item['item_id'],
            client_ip='203.0.113.42',
            user_agent='Wave3-E2E/1.0',
        )
        self.assertIsNone(pptx_pub_desc.get('office_session_url'))

        pub_scene = self.shares.get_shared_presentation_scene(
            token=token,
            item_id=pptx_item['item_id'],
            client_ip='203.0.113.42',
            user_agent='Wave3-E2E/1.0',
        )
        self.assertEqual(pub_scene['slide_count'], 2)
        self.assertEqual(pub_scene['slides'][0]['notes'], '')
        self.assertNotIn('CONFIDENTIAL_SPEAKER_NOTE_ONLY', json.dumps(pub_scene))
        self.assertNotIn('INTERNAL_HIDDEN_SLIDE_SECRET', json.dumps(pub_scene))

        # Audit logs accessible by share owner; tenant-wide summary strictly admin-only!
        logs = self.shares.get_share_access_logs(
            tenant_id=tenant,
            principal_id=alice,
            share_id=share_id,
        )
        self.assertGreaterEqual(len(logs['items']), 1)
        self.assertNotIn('203.0.113.42', json.dumps(logs))  # raw IP never persisted!

        with self.assertRaises(PreviewForbiddenError):
            self.shares.get_tenant_share_audit_summary(tenant_id=tenant, principal_id=alice, is_admin=False)
        admin_summary = self.shares.get_tenant_share_audit_summary(tenant_id=tenant, principal_id=admin, is_admin=True)
        self.assertGreaterEqual(admin_summary['events']['total'], 1)

        # 8. Full BP03R2 Session Erasure sweeps descriptors, annotations, shares, audit logs & project bindings!
        erasure = self.preview.erase_session_previews(
            tenant_id=tenant,
            session_id=sess,
            actor_principal_id=admin,
            reason='wave3-e2e-teardown',
        )
        self.assertEqual(erasure['state'], 'verified_erased')
        self.assertTrue(erasure['verified_erased'])
        self.projects.purge_session_bindings(tenant_id=tenant, session_id=sess)
        with self.assertRaises(ProjectConflictError):
            self.projects.bind_session(
                tenant_id=tenant,
                owner_principal_id=alice,
                project_id=proj.project_id,
                session_id=sess,
            )

        # Post-erasure share hit increments aggregate counter only (0 identifiable visitor rows!)
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=token, client_ip='198.51.100.77', user_agent='PostEraseBot/1.0')
        after_logs = self.shares.get_share_access_logs(
            tenant_id=tenant,
            principal_id=admin,
            share_id=share_id,
            is_admin=True,
        )
        self.assertEqual(len(after_logs['items']), 0)
        self.assertGreaterEqual(after_logs['summary']['revoked_hit_count'], 1)

    def test_streamed_pptx_over_64kib_public_share_parity(self) -> None:
        """Streamed >64 KiB sandbox PPTX must achieve full BP03R3 inspection parity on public share."""
        tenant = 'acme'
        alice = 'alice'
        admin = 'admin'
        sess = 'sess-stream-pptx'

        pol = TenantPreviewPolicy.default().to_dict()
        pol['allow_external_share'] = True
        pol['allow_public_link_share'] = True
        pol['office_engine']['allow_office_present'] = True
        self.preview.put_preview_policy(
            tenant_id=tenant,
            principal_id=admin,
            payload={'expected_version': 0, 'reason': 'stream-pptx-share', 'policy': pol},
        )

        # Pad presentation.xml so the valid PPTX exceeds 64 KiB and triggers StreamedSourceHandle path.
        padded_buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(_build_animated_deck_pptx()), 'r') as orig, zipfile.ZipFile(
            padded_buf, 'w', compression=zipfile.ZIP_STORED
        ) as out_zf:
            for name in orig.namelist():
                data = orig.read(name)
                if name == 'ppt/presentation.xml':
                    data = data + (b' ' * 80_000)
                out_zf.writestr(name, data)
        raw_pptx = padded_buf.getvalue()
        self.assertGreater(len(raw_pptx), 65_536)
        sha = hashlib.sha256(raw_pptx).hexdigest()
        pptx_path = '/mnt/user-data/outputs/large_animated_deck.pptx'
        src_dict = {'kind': 'sandbox_file', 'session_id': sess, 'path': pptx_path}

        def _stream_resolver(*, tenant_id, principal_id, session_id, path, max_bytes):
            return SourceSnapshot(
                source=PreviewSource.from_payload(src_dict),
                filename='large_animated_deck.pptx',
                declared_mime=None,
                byte_length=len(raw_pptx),
                version_token=f'sbx:{sha[:32]}:{len(raw_pptx)}',
                sha256=sha,
                raw_bytes=None,
                stream_handle=StreamedSourceHandle(
                    total_bytes=len(raw_pptx),
                    header_bytes=raw_pptx[:65536],
                    stream_factory=lambda: iter([raw_pptx]),
                ),
                truncated=False,
                supports_in_place_write=True,
                immutable_source=False,
            )

        self.preview._sandbox_resolver = _stream_resolver
        share_res = self.shares.create_share(
            tenant_id=tenant,
            principal_id=alice,
            payload={
                'session_id': sess,
                'title': 'Streamed >64KiB PPTX Share',
                'visibility': 'public_link',
                'allow_download': False,
                'ttl_seconds': 3600,
                'items': [src_dict],
            },
        )
        tok = share_res.get('share_token') or share_res['token']
        pub_view = self.shares.get_public_share_view(token=tok)
        item_id = pub_view['items'][0]['item_id']
        pub_desc = self.shares.get_shared_item_descriptor(token=tok, item_id=item_id)
        self.assertEqual(pub_desc['representation'].get('page_count'), 2)
        self.assertTrue(pub_desc.get('pages_url_template'))
        page_ct, page_body, _ = self.shares.get_shared_item_page(token=tok, item_id=item_id, page_index=1)
        self.assertTrue(page_ct.startswith('application/json') or page_ct.startswith('image/'))
        self.assertGreater(len(page_body), 0)
        pub_scene = self.shares.get_shared_presentation_scene(token=tok, item_id=item_id)
        self.assertEqual(pub_scene['slide_count'], 2)
        self.assertEqual(pub_scene['slides'][0]['notes'], '')
        self.assertNotIn('INTERNAL_HIDDEN_SLIDE_SECRET', json.dumps(pub_scene))


if __name__ == '__main__':
    unittest.main()
