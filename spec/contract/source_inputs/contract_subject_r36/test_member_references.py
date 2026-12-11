from dataclasses import replace
import hashlib
import json
import unittest

from .member_references import compare_member_references
from .subject import Member, MemberBytes, Subject, accepted_blueprint, compare
from .test_subject import REPO


SELECTED_MEMBERS = (
    Member('schema', 'schema-one', 'sha256:622ed35c32d167aa5708c38c0c76a082208d982119702c794da785ccaa751175', 91),
    Member('fixture', 'fixture-one', 'sha256:480769b585715aa3575705c51946d48ec1777c1a1525d90c7b2496bddada30cc', 223),
    Member('conformance', 'case-one', 'sha256:c77eeb43d31b3a78a85eec001a5e375f501159d1e660e12c28fa5fafb2c77cb4', 357),
)


def payload(role, name, **references):
    document = dict(profile='r36-contract-member-references-fixture-v1', role=role, name=name, **references)
    data = json.dumps(document, sort_keys=True, separators=(',', ':')).encode('ascii')
    return MemberBytes(role, name, data)


def reference(item):
    return dict(role=item.role, name=item.name, digest='sha256:' + hashlib.sha256(item.data).hexdigest())


class MemberReferences(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = Subject('ContractRevision', 'Contract revision authority', 'fixture-contract', '1',
                               accepted_blueprint(REPO), 'fixture-compatibility-1', 'fixture-encoding-1',
                               SELECTED_MEMBERS)

    def setUp(self):
        self.schema = payload('schema', 'schema-one')
        self.fixture = payload('fixture', 'fixture-one', schema=reference(self.schema))
        self.case = payload('conformance', 'case-one', schema=reference(self.schema), fixture=reference(self.fixture))
        self.payloads = (self.schema, self.fixture, self.case)

    def subject_for(self, payloads):
        members = tuple(Member(**reference(item), length=len(item.data)) for item in payloads)
        return replace(self.selected, members=members)

    def assert_graph_rejection(self, payloads, reason):
        # Select this isolated fault deliberately so CT480 accepts the bytes first.
        subject = self.subject_for(payloads)
        self.assertEqual(compare(subject, subject, payloads, root=REPO).state, 'revalidated')
        result = compare_member_references(subject, subject, payloads, root=REPO)
        self.assertEqual((result.state, result.reason, result.checkpoint), ('blocked', reason, None))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.contract_issued or result.gate_passed)

    def test_exact_internal_references_from_selected_member_bytes(self):
        observed = self.subject_for(self.payloads)
        outer = compare(self.selected, observed, self.payloads, root=REPO)
        result = compare_member_references(self.selected, observed, self.payloads, root=REPO)
        self.assertEqual((result.state, result.reason), ('revalidated', 'contract-member-references-comparison-only'))
        self.assertRegex(result.checkpoint, r'^sha256:[a-f0-9]{64}$')
        self.assertNotEqual(outer.checkpoint, result.checkpoint)
        self.assertTrue(result.unresolved)
        self.assertFalse(result.contract_issued or result.gate_passed)

    def test_outer_selection_drift_blocks_before_internal_decode(self):
        changed = (*self.payloads[:2], replace(self.case, data=b'changed'))
        observed = self.subject_for(changed)
        result = compare_member_references(self.selected, observed, changed, root=REPO)
        self.assertEqual((result.state, result.reason, result.checkpoint), ('blocked', 'contract-subject-drift', None))
        result = compare_member_references(self.selected, self.selected, changed, root=REPO)
        self.assertEqual((result.state, result.reason, result.checkpoint), ('blocked', 'contract-member-integrity', None))

    def test_fixture_must_reference_exact_schema(self):
        for fault in ({'name': 'absent'}, {'role': 'fixture'}, {'digest': 'sha256:' + '0' * 64}):
            with self.subTest(fault=fault):
                fixture = payload('fixture', 'fixture-one', schema={**reference(self.schema), **fault})
                case = payload('conformance', 'case-one', schema=reference(self.schema), fixture=reference(fixture))
                self.assert_graph_rejection((self.schema, fixture, case), 'contract-internal-member-reference')

    def test_conformance_each_reference_must_be_exact(self):
        for field, target in (('schema', self.schema), ('fixture', self.fixture)):
            for fault in ({'name': 'absent'}, {'digest': 'sha256:' + '0' * 64}):
                with self.subTest(field=field, fault=fault):
                    references = dict(schema=reference(self.schema), fixture=reference(self.fixture))
                    references[field] = {**reference(target), **fault}
                    changed = payload('conformance', 'case-one', **references)
                    self.assert_graph_rejection((*self.payloads[:2], changed), 'contract-internal-member-reference')

    def test_conformance_cannot_pair_two_valid_inconsistent_references(self):
        other_schema = payload('schema', 'schema-two')
        other_fixture = payload('fixture', 'fixture-two', schema=reference(other_schema))
        other_case = payload('conformance', 'case-two', schema=reference(other_schema), fixture=reference(other_fixture))
        unchanged = (*self.payloads, other_schema, other_fixture, other_case)
        subject = self.subject_for(unchanged)
        self.assertEqual(compare_member_references(subject, subject, unchanged, root=REPO).state, 'revalidated')
        wrong_case = payload('conformance', 'case-one', schema=reference(other_schema), fixture=reference(self.fixture))
        wrong = (self.schema, self.fixture, wrong_case, other_schema, other_fixture, other_case)
        self.assert_graph_rejection(wrong, 'contract-conformance-fixture-schema')

    def test_every_schema_and_fixture_is_reachable_from_conformance(self):
        orphan_schema = payload('schema', 'orphan-schema')
        orphan_fixture = payload('fixture', 'orphan-fixture', schema=reference(self.schema))
        for orphan in (orphan_schema, orphan_fixture):
            with self.subTest(role=orphan.role):
                self.assert_graph_rejection((*self.payloads, orphan), 'contract-unreferenced-member')

    def test_document_must_have_exact_fields_identity_and_encoding(self):
        for data in (
            payload('conformance', 'wrong-name', schema=reference(self.schema), fixture=reference(self.fixture)).data,
            payload('conformance', 'case-one', schema=reference(self.schema)).data,
            payload('conformance', 'case-one', schema=reference(self.schema), fixture=reference(self.fixture),
                    extra='extension').data,
            b'{"name":"shadow",' + self.case.data[1:],
            self.case.data + b'\n',
            b'\xff',
        ):
            with self.subTest(data=data):
                self.assert_graph_rejection((*self.payloads[:2], replace(self.case, data=data)),
                                            'contract-member-document')
