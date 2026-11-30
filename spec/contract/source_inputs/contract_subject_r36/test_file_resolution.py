from dataclasses import replace
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import file_resolution
from .member_references import compare_member_references
from .subject import Member, Subject, accepted_blueprint
from .test_member_references import SELECTED_MEMBERS, payload, reference
from .test_subject import REPO


class MemberFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = Subject('ContractRevision', 'Contract revision authority', 'fixture-contract', '1',
                               accepted_blueprint(REPO), 'fixture-compatibility-1', 'fixture-encoding-1',
                               SELECTED_MEMBERS)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='veronica-r36-contract-files-')
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name).resolve()
        self.package = self.directory / 'package'
        self.schema = payload('schema', 'schema-one')
        self.fixture = payload('fixture', 'fixture-one', schema=reference(self.schema))
        self.case = payload('conformance', 'case-one', schema=reference(self.schema), fixture=reference(self.fixture))
        self.payloads = (self.schema, self.fixture, self.case)
        for item in self.payloads:
            path = self.path_for(item)
            path.parent.mkdir(parents=True)
            path.write_bytes(item.data)

    def path_for(self, item):
        return self.package / item.role / (item.name + '.json')

    def check(self, *, expected=None, observed=None, package=None):
        return file_resolution.resolve_member_files(
            self.selected if expected is None else expected,
            self.selected if observed is None else observed,
            root=REPO, package=self.package if package is None else package,
        )

    def assert_stopped(self, result, state, reason):
        self.assertEqual((result.state, result.reason, result.checkpoint), (state, reason, None))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.contract_issued or result.gate_passed)

    def test_exact_package_hands_same_bytes_to_ct481(self):
        result = self.check()
        direct = compare_member_references(self.selected, self.selected, self.payloads, root=REPO)
        self.assertEqual(result, direct)
        self.assertEqual(result.state, 'revalidated')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.contract_issued or result.gate_passed)

    def test_unselected_subject_stops_before_file_resolution(self):
        with patch.object(file_resolution, '_read_package') as read:
            self.assert_stopped(self.check(observed=replace(self.selected, revision='2')),
                                'blocked', 'contract-subject-drift')
            bad_type = replace(self.selected, branch='KernelBaselineRevision')
            self.assert_stopped(self.check(expected=bad_type, observed=bad_type),
                                'unresolved', 'typed-contract-subject')
            read.assert_not_called()

    def test_symlink_at_ancestor_package_role_or_member(self):
        alias = self.directory / 'alias'
        alias.symlink_to(self.package, target_is_directory=True)
        self.assert_stopped(self.check(package=alias), 'blocked', 'contract-package-member-type')
        alias.unlink()
        alias.symlink_to(self.directory, target_is_directory=True)
        self.assert_stopped(self.check(package=alias / 'package'), 'blocked', 'contract-package-member-type')
        role = self.path_for(self.fixture).parent
        moved = role.rename(self.directory / 'moved-role')
        role.symlink_to(moved, target_is_directory=True)
        self.assert_stopped(self.check(), 'blocked', 'contract-package-member-type')
        role.unlink()
        moved.rename(role)
        path = self.path_for(self.fixture)
        moved = path.rename(self.directory / 'moved-member')
        path.symlink_to(moved)
        self.assert_stopped(self.check(), 'blocked', 'contract-package-member-type')

    def test_unexpected_layout_and_missing_exact_name(self):
        extra = self.package / 'metadata.json'
        extra.write_bytes(b'{}')
        self.assert_stopped(self.check(), 'blocked', 'contract-package-layout')
        extra.unlink()
        path = self.path_for(self.fixture)
        moved = path.rename(path.with_name('other.json'))
        self.assert_stopped(self.check(), 'blocked', 'contract-package-layout')
        moved.unlink()
        self.assert_stopped(self.check(), 'unresolved', 'contract-package-read')

    def test_rejects_hard_link_and_nonregular_member(self):
        path = self.path_for(self.fixture)
        os.link(path, self.directory / 'external-name')
        self.assert_stopped(self.check(), 'blocked', 'contract-package-member-type')
        path.unlink()
        os.mkfifo(path)
        self.assert_stopped(self.check(), 'blocked', 'contract-package-member-type')

    def test_bytes_from_disk_still_require_committed_integrity_and_valid_internal_references(self):
        path = self.path_for(self.case)
        path.write_bytes(b' ' * len(self.case.data))
        self.assert_stopped(self.check(), 'blocked', 'contract-member-integrity')
        wrong = payload('conformance', self.case.name,
                        schema=reference(self.schema), fixture={**reference(self.fixture), 'name': 'absent'})
        path.write_bytes(wrong.data)
        subject = replace(self.selected, members=(*SELECTED_MEMBERS[:2], Member(**reference(wrong), length=len(wrong.data))))
        self.assert_stopped(self.check(expected=subject, observed=subject),
                            'blocked', 'contract-internal-member-reference')

    def test_file_replaced_after_read_blocks_even_with_same_bytes(self):
        read_member = file_resolution._read_member

        def replace_after_read(directory, name, length):
            captured = read_member(directory, name, length)
            if name == 'fixture-one.json':
                replacement = self.directory / 'replacement'
                replacement.write_bytes(self.fixture.data)
                replacement.replace(self.path_for(self.fixture))
            return captured

        with patch.object(file_resolution, '_read_member', side_effect=replace_after_read):
            self.assert_stopped(self.check(), 'blocked', 'contract-package-drift')
