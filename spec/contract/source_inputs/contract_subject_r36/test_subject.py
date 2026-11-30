from dataclasses import replace
from pathlib import Path
import shutil
import tempfile
import unittest

from .subject import BRANCH, OWNER, Member, MemberBytes, Subject, accepted_blueprint, compare, digest_bytes


REPO = Path(__file__).resolve().parents[4]
SELECTED_MEMBERS = (
    Member('schema', 'definition', 'sha256:a2c799262a3ce3c19ef5cdd983bf3d12b43ab3c426227091b909dcb7054738c0', 17),
    Member('fixture', 'case', 'sha256:bba2d36669004a3ef16764b0dfe370dfc0c22263976dfd3d896370b3fa39be0d', 16),
    Member('conformance', 'test', 'sha256:b2a171c9bbcafad0eaf5a50d2f70b8568e50be35d7644e02fa62484b417e38cc', 13),
)


class SubjectComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blueprint = accepted_blueprint(REPO)

    def setUp(self):
        self.selected = Subject('ContractRevision', 'Contract revision authority', 'fixture-contract', '1',
                                self.blueprint, 'fixture-compatibility-1', 'fixture-encoding-1', SELECTED_MEMBERS)
        self.payloads = (
            MemberBytes('schema', 'definition', b'{"type":"object"}'),
            MemberBytes('fixture', 'case', b'{"example":true}'),
            MemberBytes('conformance', 'test', b'fixture-check'),
        )
        members = tuple(Member(item.role, item.name, digest_bytes(item.data), len(item.data))
                        for item in self.payloads)
        self.subject = Subject(BRANCH, OWNER, 'fixture-contract', '1', self.blueprint,
                               'fixture-compatibility-1', 'fixture-encoding-1', members)

    def check(self, *, expected=None, actual=None, payloads=None, root=REPO):
        return compare(self.selected if expected is None else expected,
                       self.subject if actual is None else actual,
                       self.payloads if payloads is None else payloads, root=root)

    def test_exact_content_binds_the_complete_accepted_input(self):
        self.assertEqual((len(self.blueprint.members), len(self.blueprint.adrs)), (15, 60))
        result = self.check()
        self.assertEqual(result.state, 'revalidated')
        self.assertRegex(result.checkpoint, r'^sha256:[a-f0-9]{64}$')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.contract_issued or result.gate_passed)

    def test_selected_subject_cannot_use_old_or_incomplete_blueprint(self):
        for changes in (
            {'revision': 'veronica-blueprint-kernel-v1-revision-0034'},
            {'members': self.blueprint.members[:-1]},
            {'adrs': self.blueprint.adrs[:-1]},
            {'adrs': tuple(reversed(self.blueprint.adrs))},
            {'adrs': (self.blueprint.adrs[1], *self.blueprint.adrs[1:])},
            {'acceptance_id': 'unselected'},
        ):
            with self.subTest(fields=tuple(changes)):
                subject = replace(self.subject, blueprint=replace(self.blueprint, **changes))
                self.assertEqual(self.check(expected=subject, actual=subject).reason,
                                 'contract-blueprint-selection')

    def test_subject_branches_and_exact_version_selection(self):
        for changes, reason in (
            ({'branch': 'ApplicationDependencyLockRevision'}, 'typed-contract-subject'),
            ({'identity': 'latest'}, 'typed-contract-subject'),
            ({'owner': 'Provider Lifecycle Authority'}, 'typed-contract-subject'),
            ({'compatibility_version': 'fixture-compatibility-2'}, 'contract-subject-drift'),
            ({'encoding_version': 'fixture-encoding-2'}, 'contract-subject-drift'),
        ):
            with self.subTest(changes=changes):
                self.assertEqual(self.check(actual=replace(self.subject, **changes)).reason, reason)

    def test_exact_artifact_set_order_type_and_integrity(self):
        schema, fixture, conformance = self.payloads
        for payloads, reason in (
            ((schema, fixture), 'contract-member-closure'),
            ((*self.payloads, schema), 'contract-member-closure'),
            ((fixture, schema, conformance), 'contract-member-reference'),
            ((replace(schema, role='fixture'), fixture, conformance), 'contract-member-reference'),
            ((replace(schema, data=bytearray(schema.data)), fixture, conformance),
             'typed-contract-member-bytes'),
            ((replace(schema, data=b'x' * len(schema.data)), fixture, conformance),
             'contract-member-integrity'),
            ((replace(schema, data=schema.data + b' '), fixture, conformance),
             'contract-member-integrity'),
        ):
            with self.subTest(reason=reason):
                self.assertEqual(self.check(payloads=payloads).reason, reason)
        missing = replace(self.subject, members=self.subject.members[:-1])
        duplicate = replace(self.subject, members=(*self.subject.members, self.subject.members[0]))
        for subject in (missing, duplicate):
            self.assertEqual(self.check(expected=subject, actual=subject).reason, 'contract-member-declarations')

    def test_resealed_observed_artifact_cannot_replace_the_independent_selection(self):
        changed_bytes = b'other-fixture'
        schema, fixture, conformance = self.payloads
        payloads = (schema, fixture, replace(conformance, data=changed_bytes))
        first, second, selected = self.subject.members
        observed = replace(self.subject, members=(first, second, replace(selected, digest=digest_bytes(changed_bytes))))
        result = self.check(actual=observed, payloads=payloads)
        self.assertEqual((result.state, result.reason, result.checkpoint), ('blocked', 'contract-subject-drift', None))

    def test_package_resolves_in_no_git_export_and_rejects_damaged_acceptance(self):
        with tempfile.TemporaryDirectory(prefix='veronica-contract-subject-') as directory:
            root = Path(directory)
            package = Path('spec/blueprint/revisions') / self.blueprint.revision
            shutil.copytree(REPO / package, root / package)
            self.assertFalse((root / '.git').exists())
            self.assertEqual(self.check(root=root), self.check())
            acceptance = root / package / 'ACCEPTANCE_RECORD'
            acceptance.write_bytes(acceptance.read_bytes().replace(b'decision: accepted', b'decision: denied'))
            self.assertEqual(self.check(root=root).reason, 'contract-blueprint-resolution')
