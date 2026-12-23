from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from veronica import skills
from veronica.artifact_delivery import ArtifactDelivery, AcceptanceRules


class SkillTests(unittest.TestCase):
    def test_exact_closed_package(self):
        self.assertEqual(skills.discover(set()), [])
        tools = {'present_files', 'sandbox_write_file'}
        self.assertEqual(len(skills.discover(tools)), 5)
        self.assertEqual(skills.discover(tools, []), [])
        for item in skills.discover(tools):
            self.assertNotIn('guide', item)
            self.assertTrue(skills.package(item['name'], item['version']).guide)
        with self.assertRaises(ValueError):
            skills.package('frontend-design', '2.0.0')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'skills'
            shutil.copytree(skills.ROOT, root)
            extra = root / 'frontend-design' / 'install.sh'
            extra.write_text('exit 0')
            with self.assertRaises(PermissionError):
                skills.package('frontend-design', '1.0.0', root)
            extra.unlink()
            guide = extra.with_name('SKILL.md')
            guide.write_bytes(b'x' * guide.stat().st_size)
            with self.assertRaises(PermissionError):
                skills.package('frontend-design', '1.0.0', root)

    def test_activation_is_read_only_and_task_bound(self):
        with tempfile.TemporaryDirectory() as root:
            owner = ('t', 'p', 's')
            d = ArtifactDelivery(root, owner, lambda: True)
            d.bind_task('w', AcceptanceRules())
            rev = skills.package('frontend-design', '1.0.0')
            decision = skills.authorize_revision(d.root, owner, 'model', rev)
            self.assertEqual(decision.allowed_operations, ('read-guidance',))
            d.skill_check = skills.package
            d.activate(rev.name, rev.version)
            reopened = ArtifactDelivery(root, owner, lambda: True)
            reopened.bind_task('w', AcceptanceRules())
            reopened.skill_check = skills.package
            with self.assertRaisesRegex(PermissionError, 'locked'):
                reopened.activate('document-export', '1.0.0')
            with self.assertRaisesRegex(ValueError, 'missing-skill-output'):
                reopened.present([{'path': 'notes.md'}], None, turn_id='t', call_id='c', limit=1)

    def test_data_consistency(self):
        skill = skills.package('data-analysis-viz', '1.0.0')
        parts = {'data.csv': b'category,value,unit\nA,10,kg', 'chart.png': b'png',
                 'report.md': b'|category|value|unit|\n|---|---|---|\n|A|10|kg|'}
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda path, _: (parts[path], 'v')):
            files = [dict(path=k) for k in parts]
            self.assertEqual(len(skills.validate_set(skill, files, None)), 3)
            parts['report.md'] = parts['report.md'].replace(b'kg', b'km')
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                skills.validate_set(skill, files, None)

    def test_safety_head_cannot_be_reissued_after_revocation(self):
        with tempfile.TemporaryDirectory() as root:
            args = (Path(root), ('tenant', 'owner', 'session'), 'm', skills.package('frontend-design', '1.0.0'))
            first = skills.authorize_revision(*args)
            self.assertEqual(first, skills.authorize_revision(*args))
            self.assertTrue(skills.authorize_revision(*args, revoke=True).revoked)
            with self.assertRaisesRegex(ValueError, 'read-current|read-revoked'):
                skills.authorize_revision(*args)

    def test_source_identifier_requires_exact_reference(self):
        rev = skills.package('deep-research', '1.0.0')
        parts = {'report.md': b'[s10]', 'sources.json': b'[{"source_id":"s1","title":"Title","url":"https://example.org"}]'}
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda path, _: (parts[path], 'v')):
            files = [dict(path=k) for k in parts]
            with self.assertRaisesRegex(ValueError, 'invalid-source'):
                skills.validate_set(rev, files, None)
            parts['report.md'] = b'[s1] [s10]'
            with self.assertRaisesRegex(ValueError, 'unregistered-source'):
                skills.validate_set(rev, files, None)
            parts['report.md'] = b'[s1]'
            self.assertEqual(len(skills.validate_set(rev, files, None)), 2)

    def test_slide_preview_must_match_render(self):
        from io import BytesIO
        from zipfile import ZipFile
        import json
        import hashlib
        rev = skills.package('ppt-generation', '1.0.0')
        buf = BytesIO()
        with ZipFile(buf, 'w') as archive:
            archive.writestr('ppt/presentation.xml', '<p xmlns:r="id"><sldIdLst><sldId r:id="slide"/></sldIdLst></p>')
            archive.writestr('ppt/_rels/presentation.xml.rels', '<rels><Relationship Id="slide" Target="slides/slide1.xml"/></rels>')
            archive.writestr('ppt/slides/slide1.xml', '<slide><sp><ph type="title"/><t>Headline</t></sp></slide>')
        parts = {'deck.pptx': buf.getvalue(), 'preview.png': b'preview'}
        observed = dict(source=hashlib.sha256(buf.getvalue()).hexdigest(), pages=1, preview='wrong')
        def render(**kwargs):
            return {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(observed)}}}
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda path, _: (parts[path], 'v')):
            files = [dict(path=k) for k in parts]
            with self.assertRaisesRegex(ValueError, 'slide-render-unverified'):
                skills.validate_set(rev, files, render)
            observed['preview'] = hashlib.sha256(b'preview').hexdigest()
            self.assertEqual(len(skills.validate_set(rev, files, render)), 2)
