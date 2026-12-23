import base64
from pathlib import Path
import os
import json
import shlex
import tempfile
import unittest

from veronica.artifact_delivery import ArtifactDelivery
from veronica.adapters.artifact_scan_boundary import inspect_content
from veronica.adapters.sandbox_file_worker import operate


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.sandbox = self.root / 'sandbox'
        (self.sandbox / 'outputs').mkdir(parents=True)
        self.path = '/mnt/user-data/outputs/file.txt'
        self.local = self.sandbox / 'outputs/file.txt'
        self.local.write_text('你好' * 50000)
        self.now = 1800000000
        self.active = True
        self.delivery = self.service()

    def service(self, tenant='tenant', **kwargs):
        return ArtifactDelivery(self.root, (tenant, 'alice', 's'), lambda: self.active,
                                clock=lambda: self.now, **kwargs)

    def execute(self, command, **kwargs):
        req = json.loads(base64.b64decode(shlex.split(command)[-1]))
        return {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, self.sandbox))}}}

    def publish(self, key='one'):
        return self.delivery.publish(self.path, self.execute, key=key)

    def test_source_loss_during_pagination(self):
        for error, after_page, status in (
            ('not-found', False, 'rejected'), ('source-changed', False, 'source_changed'),
            ('not-found', True, 'source_changed'), ('invalid-offset', True, 'source_changed'),
            ('inaccessible', True, 'source_changed'),
        ):
            def execute(command, **kwargs):
                if after_page and not json.loads(base64.b64decode(shlex.split(command)[-1]))['offset']:
                    return self.execute(command, **kwargs)
                failure = dict(ok=False, error='sandbox-file-' + error)
                return {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(failure)}}}
            result = self.delivery.present([dict(path=self.path)], execute, turn_id='turn', call_id='tc', limit=1)
            self.assertEqual(result['files'][0]['status'], status)

    def test_missing_blob_does_not_disclose_host_path(self):
        revision = self.publish()['revision_id']
        (self.delivery.root / 'blobs' / revision).unlink()
        with self.assertRaisesRegex(PermissionError, '^delivery-unavailable$'):
            self.delivery.resolve(revision, content=True)

    def test_history_and_scope(self):
        original = self.local.read_bytes()
        first = self.publish()
        self.assertEqual(first, self.publish())
        self.local.write_text('new bytes')
        with self.assertRaisesRegex(ValueError, 'idempotency-conflict'):
            self.publish()
        second = self.publish('two')
        self.assertEqual(first['artifact_id'], second['artifact_id'])
        rev = first['revision_id']
        self.assertNotEqual(rev, second['revision_id'])
        self.assertEqual(self.service().resolve(rev, content=True)[1], original)
        with self.assertRaises(KeyError):
            self.service('other').resolve(rev, content=True)
        self.active = False
        with self.assertRaises(PermissionError):
            self.delivery.resolve(rev, content=True)

    def test_revocation_and_expiry(self):
        for reason in ('revoked', 'quarantined', 'deleted', 'expired'):
            rev = self.publish(reason)['revision_id']
            if reason == 'expired':
                self.now += 3600
            else:
                self.delivery.resolve(rev, withdraw=reason)
            with self.assertRaises(PermissionError):
                self.delivery.resolve(rev, content=True)
            self.assertEqual(self.delivery.resolve(rev)['reason'], reason)

    def test_failed_and_timed_out_scans(self):
        def timeout(*args, **kwargs):
            raise TimeoutError
        self.local.write_text('EICAR-STANDARD-ANTIVIRUS-TEST-FILE')
        for i, service in enumerate((self.delivery, self.service(scanner=timeout))):
            result = service.publish(self.path, self.execute, key=str(i))
            self.assertEqual(result['status'], 'rejected')
            with self.assertRaises(PermissionError):
                service.resolve(result['revision_id'], content=True)

    def test_denied_successor_and_legal_deletion(self):
        rev = self.publish()['revision_id']
        self.delivery.resolve(rev, withdraw='quarantined')
        self.assertEqual(self.delivery.resolve(rev, withdraw='deleted')['reason'], 'deleted')
        self.assertFalse((self.delivery.root / 'blobs' / rev).exists())

    def test_scan_subject_and_wall_clock(self):
        def mismatch(data, representation, **kwargs):
            return inspect_content(b'other', representation, **kwargs)
        with self.assertRaisesRegex(ValueError, 'attestation'):
            self.service(scanner=mismatch).publish(self.path, self.execute, key='wrong')

        def slow(data, representation, **kwargs):
            self.now += 3601
            return inspect_content(data, representation, **kwargs)
        res = self.service(scanner=slow).publish(self.path, self.execute, key='slow')
        self.assertEqual(res['status'], 'rejected')
        self.assertEqual(inspect_content(b'<img src="https://example.org/a">',
                         'utf8-html', subject='test').outcome, 'unresolved')

    def test_invalid_source_and_version_drift(self):
        with self.assertRaises(ValueError):
            self.delivery.publish('/mnt/user-data/outputs/../workspace/a', self.execute, key='bad')
        def change(**kwargs):
            page = self.execute(**kwargs)
            self.local.write_text('replaced')
            return page
        with self.assertRaises(ValueError):
            self.delivery.publish(self.path, change, key='changed')
        self.local.unlink()
        os.mkfifo(self.local)
        with self.assertRaises(ValueError):
            self.publish()
        self.local.unlink()
        self.local.symlink_to(self.root / 'outside')
        with self.assertRaises(ValueError):
            self.publish()

    def test_uncovered_references_and_compressed_private_content(self):
        from io import BytesIO
        from zipfile import ZipFile, ZIP_DEFLATED
        for markup in (b'<body background="wall.png">',
                       b'<meta content="0;url=https://example.org/" http-equiv="refresh">'):
            self.assertEqual(inspect_content(markup, 'utf8-html', subject='test').outcome, 'unresolved')
        buffer = BytesIO()
        with ZipFile(buffer, 'w', compression=ZIP_DEFLATED) as archive:
            archive.writestr('word/document.xml', '<doc>Bearer ' + 'a' * 30 + '</doc>')
        self.assertEqual(inspect_content(buffer.getvalue(), 'ooxml-docx', subject='test').outcome, 'failed')

    def test_batch_acceptance_and_immutable_rules(self):
        from veronica.artifact_acceptance import AcceptanceRules
        files = {'ok.csv': '姓名,分数\n甲,2', 'bad.csv': '姓名,分数\n甲', 'bad.json': '{"a":NaN}',
                 'ok.json': '{"a":false}', 'bad.md': '```\n# Summary\n```', 'ok.md': '# Summary',
                 'bad.docx': 'PK\x03\x04', 'bad.html': '<img src="absent.png">',
                 'ok.html': '<link rel="stylesheet" href="style.css"><h1>A</h1>', 'empty.txt': ''}
        (self.local.parent / 'style.css').write_text('body { margin: 0 }')
        batch = []
        for name, text in files.items():
            (self.local.parent / name).write_text(text)
            batch.append(dict(path='/mnt/user-data/outputs/' + name))
        service = self.service(rules=AcceptanceRules(headings=('Summary',), columns=('分数',)))
        result = service.present(batch, self.execute, turn_id='turn', call_id='tc', limit=16)
        self.assertFalse(result['ok'])
        self.assertEqual([x['filename'] for x in result['files'] if x['status'] == 'available'],
                         ['ok.csv', 'ok.json', 'ok.md', 'ok.html'])
        with self.assertRaises(ValueError):
            service.present(batch * 2, self.execute, turn_id='turn', call_id='tc', limit=16)

    def test_server_rules_cannot_be_relaxed_on_retry(self):
        from veronica.artifact_acceptance import AcceptanceRules
        file = '/mnt/user-data/outputs/report.md'
        (self.local.parent / 'report.md').write_text('# Introduction')
        self.delivery.bind_task('one', AcceptanceRules(headings=('Summary',)))
        restarted = self.service()
        restarted.bind_task('one', AcceptanceRules())
        with self.assertRaisesRegex(ValueError, 'missing-markdown-heading'):
            restarted.publish(file, self.execute, key='task-one')
        restarted.bind_task('two', AcceptanceRules(headings=('Introduction',)))
        self.assertEqual(restarted.publish(file, self.execute, key='task-two')['status'], 'available')
        (self.local.parent / 'secret.css').write_text('/* Bearer ' + 'a' * 32 + ' */')
        (self.local.parent / 'x.html').write_text('<link href="secret.css" rel="stylesheet">')
        with self.assertRaisesRegex(ValueError, 'unsafe-resource'):
            restarted.publish('/mnt/user-data/outputs/x.html', self.execute, key='secret')

    def test_office_root_relationship_and_image_coverage(self):
        from io import BytesIO
        from zipfile import ZipFile
        png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        for raw, status in [(png, 'available'), (png[:8] + png[-12:], 'rejected')]:
            self.assertEqual(inspect_content(raw, 'png', subject='image').outcome == 'passed', status == 'available')
            buffer = BytesIO()
            with ZipFile(buffer, 'w') as package:
                package.writestr('[Content_Types].xml', '<Types/>')
                package.writestr('_rels/.rels', '<Relationships><Relationship Target="word/document.xml"/></Relationships>')
                package.writestr('word/document.xml', '<document/>')
                package.writestr('word/media/chart.png', raw)
            self.local.with_suffix('.docx').write_bytes(buffer.getvalue())
            row = self.delivery.publish(self.path[:-3] + 'docx', self.execute, key=status)
            self.assertEqual(row['status'], status)
        self.assertNotEqual(inspect_content(b'\xff\xd8\xff\xd9', 'jpeg', subject='test').outcome, 'passed')

    def test_retry_deleted_after_blob_error(self):
        from unittest.mock import patch
        revision = self.publish()['revision_id']
        with patch('veronica.artifact_delivery.ArtifactBlobs.delete', side_effect=OSError):
            with self.assertRaises(OSError):
                self.delivery.resolve(revision, withdraw='deleted')
        self.assertEqual(self.service().resolve(revision, withdraw='deleted')['reason'], 'deleted')

    def test_multiple_steps_in_one_dispatcher_keep_lineage(self):
        first = self.delivery.publish(self.path, self.execute, key='a', turn_id='a', call_id='one')
        self.local.write_text('new')
        second = self.delivery.publish(self.path, self.execute, key='b', turn_id='b', call_id='two')
        self.assertEqual(second['previous'], first['revision_id'])
        self.assertEqual(second['artifact_id'], first['artifact_id'])

    def test_decoder_pixel_limit_is_a_file_level_rejection(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        class PixelLimit(Exception):
            pass
        image = SimpleNamespace(open=Mock(side_effect=PixelLimit), DecompressionBombError=PixelLimit)
        with patch.dict('sys.modules', PIL=SimpleNamespace(Image=image)):
            self.assertEqual(inspect_content(b'\xff\xd8\xff\xd9', 'jpeg', subject='test').outcome, 'unresolved')

    def test_closure_rejects_cycles_external_and_parent_paths(self):
        html = self.local.with_suffix('.html')
        html.write_text('<link href="a.css" rel="stylesheet">')
        for css in ('@import "a.css";', 'a{background:url(https://example.org/image.png)}',
                    'a{background:url(%2e%2e/private.png)}', '@import "//example.org/remote.css";'):
            self.local.with_name('a.css').write_text(css)
            with self.assertRaises(ValueError):
                self.delivery.publish(self.path[:-3] + 'html', self.execute, key='css')

    def test_shared_resource_depth_is_path_specific(self):
        for a, b in zip('zabc', 'abcd'):
            self.local.with_name(a+'.css').write_text(f'@import "{b}.css";')
        self.local.with_name('d.css').write_text('body{}')
        self.local.with_suffix('.html').write_text('<link href="a.css"><link href="z.css">')
        with self.assertRaisesRegex(ValueError, 'resource-depth-limit'):
            self.delivery.publish(self.path[:-3] + 'html', self.execute, key='depth')

    def test_svg_paint_and_processing_instructions(self):
        for fmt in ('utf8-svg', 'utf8-html'):
            for raw in (b'<svg xml:base="https://example.org"><image href="#x"/></svg>',
                        b'<svg xmlns:x="http://www.w3.org/1999/xlink"><image x:href="https://example.org"/></svg>',
                        b'<svg fill="url(https://example.org/x)"/>', b'<svg stroke="url(other.svg)"/>',
                        b'<?xml-stylesheet href="x.css"?><svg/>'):
                self.assertNotEqual(inspect_content(raw, fmt, subject='x').outcome, 'passed')
            self.assertEqual(inspect_content(b'<svg fill="url(#gradient)"/>', fmt, subject='x').outcome, 'passed')

    def test_asset_requires_exact_live_parent(self):
        self.local.with_suffix('.html').write_text('<link href="a.css" rel="stylesheet">')
        self.local.with_name('a.css').write_text('body{}')
        first, second = [self.delivery.publish(self.path[:-3]+'html', self.execute, key=k) for k in ('a','b')]
        asset = first['assets'][0]['asset_id']
        with self.assertRaises(FileNotFoundError):
            self.delivery.resolve(second['revision_id'], content=True, asset_id=asset)
        self.delivery.resolve(first['revision_id'], withdraw='revoked')
        with self.assertRaises(PermissionError):
            self.delivery.resolve(first['revision_id'], content=True, asset_id=asset)
        self.now = second['expires']
        with self.assertRaises(PermissionError):
            self.delivery.resolve(second['revision_id'], content=True, asset_id=second['assets'][0]['asset_id'])
