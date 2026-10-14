"""Adversarial CT56 assembly checks; no contained candidate code is executed."""
import copy
import gzip
import json
import os
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

import validate_composition as v

SCRATCH = v.launcher.REPO / 'plans/contract_foundation/.checks/ct56-tests'


class CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        cls.catalog = v.assembly()
        cls.files = v.read_corpus(v.ROOT.parent)
        cls.document, cls.binary = v.package(cls.files)
        cls.reference = v.s.subject_ref(cls.document)
        cls.context = v.fixture_context(cls.document)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='case-', dir=SCRATCH)
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / 'package'
        self.path.mkdir()
        self.doc = copy.deepcopy(self.document)
        self.ref = copy.deepcopy(self.reference)
        self.cut = copy.deepcopy(self.context)
        self.write(self.binary)

    def write(self, binary):
        for name, raw in binary.items():
            path = self.path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)

    def verify(self):
        return v.verify(str(self.path), self.ref, self.cut)

    def reject(self, code=None):
        with self.assertRaises(v.Rejection) as caught: self.verify()
        if code: self.assertEqual(caught.exception.code, code)

    def reseal(self):
        (self.path / v.s.subject_path(self.ref)).unlink()
        raw = v.common.canonical_json(self.doc)
        self.ref = dict(branch='ContractRevision', **self.doc['identity'], digest=v.s.digest_bytes(raw))
        self.cut['root'] = self.ref
        self.cut['subjects'] = [dict(ref=self.ref, disposition='current')]
        self.write({v.s.subject_path(self.ref): raw,
            'index.json': v.common.canonical_json(dict(format='ct49-package-v1', root=self.ref, subjects=[self.ref]))})

    def change_group(self, change=None, raw_change=None, role=None):
        member = next(m for m in self.doc['content']['members'] if role is None or m['role'] == role)
        leaf = self.path / member['path']; raw = leaf.read_bytes()
        if change is not None:
            group = v.parse(v.expand(raw)); change(group)
            raw = v.compressed(v.json_bytes(group))
        if raw_change is not None: raw = raw_change(raw)
        leaf.unlink(); digest = v.s.digest_bytes(raw)
        member.update(path=v.s.member_path(member['role'], digest), digest=digest, length=len(raw))
        self.write({member['path']: raw})
        self.doc['content']['members'] = v.s.ordered(self.doc['content']['members'])
        self.reseal()

    def corpus_copy(self):
        path = Path(self.temporary.name) / 'corpus'; path.mkdir()
        for name, raw in self.files.items():
            if name.startswith('metadata/'): continue
            leaf = path / name; leaf.parent.mkdir(parents=True, exist_ok=True); leaf.write_bytes(raw)
        return path

    def test_full_real_corpus_resolves_through_ct49_without_grants(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            result = self.verify()
        self.assertEqual(result['candidates'], 55)
        self.assertEqual(result['candidate_files'], 457)
        self.assertEqual(result['metadata_files'], 3)
        self.assertEqual(result['schemas'], 64)
        self.assertGreater(result['references'], 1000)
        self.assertLessEqual(result['group_members'], 64)
        self.assertEqual(result['semantic_conformance'], 'unresolved')
        self.assertEqual(result['compatibility'], 'unresolved')
        self.assertFalse(result['upstream_tests_executed'])
        self.assertFalse(result['candidate_runtime_standalone'])
        for flag in v.s.NO_GRANTS: self.assertFalse(result[flag])

    def test_packaging_is_deterministic_and_preserves_all_original_bytes(self):
        doc, binary = v.package(dict(reversed(list(self.files.items()))))
        self.assertEqual((doc, binary), (self.document, self.binary))
        recovered = {}
        for m in doc['content']['members']:
            for row in json.loads(gzip.decompress(binary[m['path']]))['files']:
                recovered[row['path']] = row['text'].encode()
        self.assertEqual(recovered, self.files)
        self.assertEqual(sum(len(raw) for name, raw in recovered.items() if not name.startswith('metadata/')), 7988598)

    def test_ct49_limits_hold_without_upstream_changes(self):
        self.assertLess(len(self.binary), 512)
        self.assertLess(sum(map(len, self.binary.values())), 8*1024*1024)
        self.assertTrue(all(len(raw) <= 1048576 for raw in self.binary.values()))
        self.assertLessEqual(len(self.doc['content']['members']), 64)

    def test_relocation_needs_no_git_or_original_corpus(self):
        moved = self.path.parent / 'relocated'; self.path.rename(moved); self.path = moved
        with patch.object(v, 'read_corpus', side_effect=AssertionError('no source discovery')):
            self.assertEqual(self.verify()['artifact_assembly'], 'verified')
        self.assertFalse((self.path / '.git').exists())

    def test_r26_candidates_remain_explicit_and_r27_has_complete_adr_selection(self):
        self.assertTrue(all(c['blueprint_revision'].endswith('0026') for c in self.catalog['candidates'][:5]))
        self.assertTrue(all(c['blueprint_revision'].endswith('0027') for c in self.catalog['candidates'][5:]))
        self.assertEqual(len(self.doc['content']['blueprint']['adrs']), 56)
        self.assertIn('ADR-BP01-009-R1', [a['id'] for a in self.doc['content']['blueprint']['adrs']])

    def test_rehashed_omitted_file_cannot_become_complete(self):
        self.change_group(lambda group: group['files'].pop())
        self.reject('corpus-file-closure')

    def test_rehashed_extra_file_cannot_become_complete(self):
        def change(group):
            row = copy.deepcopy(group['files'][0]); row['path'] = 'zz-extra/file.py'
            row.update(text='', length=0, digest=v.s.digest_bytes(b''))
            group['files'].append(row)
        self.change_group(change); self.reject('corpus-file-closure')

    def test_rehashed_changed_content_cannot_replace_selected_input(self):
        def change(group):
            row = group['files'][0]; row['text'] += '\n'
            raw = row['text'].encode(); row.update(length=len(raw), digest=v.s.digest_bytes(raw))
        self.change_group(change); self.reject('corpus-integrity')

    def test_duplicate_path_is_rejected_even_with_equal_bytes(self):
        self.change_group(lambda group: group['files'].append(copy.deepcopy(group['files'][-1])))
        self.reject('group-file-identity')

    def test_wrong_order_is_not_silently_sorted(self):
        self.change_group(lambda group: group['files'].reverse())
        self.reject('group-file-order')

    def test_wrong_role_is_rejected(self):
        self.change_group(lambda group: group.update(role='schema' if group['role'] != 'schema' else 'fixture'))
        self.reject('group-shape')

    def test_wrong_inner_length_and_digest_are_rejected(self):
        self.change_group(lambda group: group['files'][0].update(length=1))
        self.reject('group-file-integrity')

    def test_escaped_paths_cannot_extract_or_alias(self):
        self.change_group(lambda group: group['files'][0].update(path='../outside'))
        self.reject('file-path')
        self.assertFalse((self.path.parent / 'outside').exists())

    def test_duplicate_json_keys_are_rejected(self):
        self.change_group(raw_change=lambda raw: v.compressed(v.expand(raw).replace(b'{', b'{"format":"bad",', 1)))
        self.reject('duplicate-key')

    def test_noncanonical_json_is_rejected(self):
        self.change_group(raw_change=lambda raw: v.compressed(v.expand(raw) + b'\n'))
        self.reject('noncanonical-group')

    def test_gzip_trailer_or_concatenation_is_not_accepted(self):
        for raw in (v.compressed(b'{}') + b'\0', v.compressed(b'{}') + v.compressed(b'')):
            with self.assertRaises(v.Rejection) as caught: v.expand(raw)
            self.assertEqual(caught.exception.code, 'noncanonical-gzip')

    def test_expansion_is_bounded_before_json_parsing(self):
        raw = v.compressed(b' ' * (v.GROUP_LIMIT+1))
        self.assertLess(len(raw), 1048576)
        with self.assertRaises(v.Rejection) as caught: v.expand(raw)
        self.assertEqual(caught.exception.code, 'expanded-resource')

    def test_truncated_and_invalid_gzip_fail_closed(self):
        for raw in (b'not gzip', v.compressed(b'{}')[:-4]):
            with self.assertRaises(v.Rejection): v.expand(raw)

    def test_removed_group_is_not_complete(self):
        member = self.doc['content']['members'].pop()
        (self.path / member['path']).unlink(); self.reseal()
        self.reject('corpus-file-closure')

    def test_wrong_accepted_adr_digest_is_rejected(self):
        self.doc['content']['blueprint']['adrs'][0]['digest'] = 'sha256:'+'0'*64
        self.reseal(); self.reject('accepted-blueprint-adrs')

    def test_forged_compatibility_or_issued_claim_is_rejected(self):
        def change(group):
            row = next((r for r in group['files'] if r['path'] == 'metadata/compatibility.json'), None)
            if row is None: return
            doc = v.parse(row['text'].encode()); doc['payload']['compatibility'] = 'passed'
            raw = v.json_bytes(doc); row.update(text=raw.decode(), digest=v.s.digest_bytes(raw), length=len(raw))
        member = next(m for m in self.doc['content']['members'] if b'metadata/compatibility.json' in v.expand(self.binary[m['path']]))
        raw = (self.path / member['path']).read_bytes(); group = v.parse(v.expand(raw)); change(group)
        (self.path / member['path']).unlink(); raw = v.compressed(v.json_bytes(group)); digest = v.s.digest_bytes(raw)
        member.update(path=v.s.member_path(member['role'], digest), digest=digest, length=len(raw))
        self.write({member['path']:raw}); self.doc['content']['members'] = v.s.ordered(self.doc['content']['members'])
        self.reseal(); self.reject('corpus-integrity')

    def test_stale_current_source_fails_despite_intact_package(self):
        self.cut['sources'][0]['disposition'] = 'revoked'
        self.cut['sources'] = v.s.ordered(self.cut['sources'])
        self.reject('current-input')

    def test_missing_or_conflicting_current_source_fails(self):
        self.cut['sources'].pop(); self.reject('current-closure')

    def test_extra_physical_file_is_rejected(self):
        (self.path / 'undeclared').write_text('extra'); self.reject('physical-closure')

    def test_optional_ct49_provenance_does_not_change_canonical_content(self):
        before = self.verify()
        (self.path / 'provenance.json').write_text('{"commit":"untrusted location metadata"}')
        self.assertEqual(self.verify(), before)

    def test_missing_physical_member_is_rejected(self):
        (self.path / self.doc['content']['members'][0]['path']).unlink(); self.reject('member-path')

    def test_symlinks_hardlinks_and_nonregular_members_are_rejected(self):
        member = self.path / self.doc['content']['members'][0]['path']
        moved = self.path.parent / 'external'; member.rename(moved); member.symlink_to(moved)
        self.reject('nonregular-path'); member.unlink(); os.link(moved, member)
        self.reject('member-resource'); member.unlink(); os.mkfifo(member)
        self.reject('nonregular-path')

    def test_linked_target_directory_is_rejected(self):
        link = self.path.parent / 'linked'; link.symlink_to(self.path, target_is_directory=True)
        with self.assertRaises(v.Rejection) as caught: v.verify(str(link), self.ref, self.cut)
        self.assertEqual(caught.exception.code, 'filesystem-rejection')

    def test_actual_corpus_omission_insertion_and_change_are_rejected(self):
        root = self.corpus_copy(); name = self.catalog['candidates'][0]['files'][0]['path']
        leaf = root / name; raw = leaf.read_bytes(); leaf.unlink()
        with self.assertRaises(v.Rejection): v.read_corpus(root)
        leaf.write_bytes(raw); extra = leaf.parent / 'extra'; extra.write_text('extra')
        with self.assertRaises(v.Rejection) as caught: v.read_corpus(root)
        self.assertEqual(caught.exception.code, 'physical-closure'); extra.unlink()
        leaf.write_bytes(raw+b'\n')
        with self.assertRaises(v.Rejection) as caught: v.read_corpus(root)
        self.assertEqual(caught.exception.code, 'corpus-integrity')

    def test_actual_corpus_link_is_rejected(self):
        root = self.corpus_copy(); name = self.catalog['candidates'][0]['files'][0]['path']
        leaf = root / name; leaf.unlink(); leaf.symlink_to(v.ROOT.parent / name)
        with self.assertRaises(v.Rejection) as caught: v.read_corpus(root)
        self.assertEqual(caught.exception.code, 'nonregular-path')

    def test_caller_cannot_select_a_rehashed_subset(self):
        catalog = copy.deepcopy(self.catalog); catalog['candidates'].pop()
        with self.assertRaises(v.Rejection) as caught: v.package(self.files, catalog)
        self.assertEqual(caught.exception.code, 'selected-corpus')

    def test_shape_profile_rejects_non_json_precision_and_depth(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1.0}', b'\xef\xbb\xbf{}', b'['*40+b'0'+b']'*40):
            with self.assertRaises(v.Rejection): v.parse(raw)

    def schema_mutation(self, mutate):
        catalog = copy.deepcopy(self.catalog); files = dict(self.files)
        row = next(r for r in catalog['candidates'][0]['files'] if r['role'] == 'schema')
        doc = json.loads(files[row['path']]); mutate(doc)
        raw = json.dumps(doc).encode(); files[row['path']] = raw
        row.update(length=len(raw), digest=v.s.digest_bytes(raw)); files.update(v.metadata(catalog))
        return files, catalog

    def test_schema_unknown_reference_never_uses_network(self):
        files, catalog = self.schema_mutation(lambda doc: doc.update({'$ref': 'https://invalid.example/missing'}))
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            with self.assertRaises(v.Rejection) as caught: v.schema_closure(files, catalog)
        self.assertEqual(caught.exception.code, 'schema-reference')

    def test_schema_unknown_dialect_and_nested_identity_fail_closed(self):
        files, catalog = self.schema_mutation(lambda doc: doc.update({'$schema': 'https://invalid.example/dialect'}))
        with self.assertRaises(v.Rejection) as caught: v.schema_closure(files, catalog)
        self.assertEqual(caught.exception.code, 'schema-identity')
        files, catalog = self.schema_mutation(lambda doc: doc.update({'$defs': {'new': {'$id': 'urn:unknown'}}}))
        with self.assertRaises(v.Rejection) as caught: v.schema_closure(files, catalog)
        self.assertIn(caught.exception.code, ('nested-schema-identity', 'schema-reference'))


def run_cases():
    names = ['test_full_real_corpus_resolves_through_ct49_without_grants',
             'test_rehashed_omitted_file_cannot_become_complete',
             'test_rehashed_changed_content_cannot_replace_selected_input',
             'test_expansion_is_bounded_before_json_parsing',
             'test_stale_current_source_fails_despite_intact_package']
    suite = unittest.TestSuite(CompositionTests(name) for name in names)
    result = unittest.TestResult(); suite.run(result)
    if not result.wasSuccessful():
        raise AssertionError(str(result.errors + result.failures))
    return dict(cases=len(names), semantic_conformance='unresolved', contract_issued=False)
