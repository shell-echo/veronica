from dataclasses import replace
import hashlib
import unittest

from .inline_closure import Bundle, Evaluation, InlineMember, Item, Manifest, compare_inline, content_digest
from .test_model import ref


def sealed(record):
    return replace(record, reference=replace(record.reference, digest=content_digest(record)))


class InlineClosure(unittest.TestCase):
    def setUp(self):
        self.evaluation = Evaluation(
            ref('BP05 Gate Definition Authority', 'definition'), ref('Contract revision authority', 'subject'),
            ref('Fixture Runner', 'gate-execution'), 'scope-one',
        )
        self.payloads = (self.payload('first', b'proof-A'), self.payload('second', b'proof-B'))
        self.items = (self.item(self.payloads[0], 'obligation-one'), self.item(self.payloads[1], 'obligation-two'))
        self.manifest, self.bundle = self.wrap(self.items)
        manifest_ref = replace(ref('Fixture Assembler', 'manifest'),
                               digest='sha256:360dd581a805c86043f96273cde6fd02fb6d55753ab044a03400f53842f35ace')
        bundle_ref = replace(ref('Fixture Packager', 'bundle'),
                             digest='sha256:9274eabe4950961c5ff9dbe7c54480c1b9f1f9ef4cc2b6148875087b528779c0')
        self.selected_manifest = Manifest(manifest_ref, self.evaluation, self.items)
        self.selected_bundle = Bundle(bundle_ref, manifest_ref, tuple(item.reference for item in self.items))

    def payload(self, name, data):
        return InlineMember(replace(ref('Fixture Producer', name), digest='sha256:' + hashlib.sha256(data).hexdigest()),
                            data)

    def item(self, payload, obligation):
        return Item(
            reference=payload.reference, producer=ref('Fixture Producer', 'producer'),
            execution=ref('Fixture Producer', 'source-execution'), subject=self.evaluation.subject,
            obligation=obligation, source_fact=ref('Fixture Source', 'fact'),
            source_decision=ref('Fixture Source', 'decision'), source_cut=ref('Fixture Source', 'cut'),
            collection=ref('Fixture Collector', 'collection'), evaluator=ref('Fixture Evaluator', 'evaluator'),
            fixture=ref('Fixture Authority', 'fixture'), environment=ref('Fixture Environment', 'environment'),
            dependency=ref('Fixture Dependency', 'dependency'), classification=ref('Fixture Classification', 'class'),
            export=ref('Fixture Export', 'export'), retention=ref('Fixture Retention', 'retention'),
            valid_from=10, expires_at=30, gaps=(), length=len(payload.content),
        )

    def wrap(self, items):
        manifest = sealed(Manifest(ref('Fixture Assembler', 'manifest'), self.evaluation, items))
        bundle = sealed(Bundle(ref('Fixture Packager', 'bundle'), manifest.reference,
                               tuple(item.reference for item in items)))
        return manifest, bundle

    def check(self, **changes):
        args = dict(expected_manifest=self.selected_manifest, observed_manifest=self.manifest, expected_bundle=self.selected_bundle,
                    observed_bundle=self.bundle, payloads=self.payloads, now=20)
        args.update(changes)
        return compare_inline(**args)

    def assert_unresolved(self, result, reason):
        self.assertEqual((result.state, result.reason), ('unresolved', reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def check_selected(self, manifest, bundle, **changes):
        return self.check(expected_manifest=manifest, observed_manifest=manifest,
                          expected_bundle=bundle, observed_bundle=bundle, **changes)

    def test_exactly_selected_manifest_bundle_and_member_bytes(self):
        result = self.check()
        self.assertEqual((result.state, result.reason), ('revalidated', 'evidence-inline-fixture-only'))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_resealed_changes_to_observed_members_do_not_change_the_selection(self):
        modified = self.payload('first', b'proof-Z')
        payloads = (modified, self.payloads[1])
        items = (self.item(modified, self.items[0].obligation), self.items[1])
        manifest, bundle = self.wrap(items)
        self.assertEqual(self.check_selected(manifest, bundle, payloads=payloads).state, 'revalidated')
        self.assert_unresolved(self.check(observed_manifest=manifest, observed_bundle=bundle, payloads=payloads),
                               'evidence-closure-selection')

    def test_each_envelope_has_its_own_verified_digest(self):
        manifest = replace(self.manifest, evaluation=replace(self.evaluation, scope='other-scope'))
        self.assert_unresolved(self.check_selected(manifest, self.bundle), 'evidence-closure-integrity')
        bundle = replace(self.bundle, reference=replace(self.bundle.reference, identity='other-bundle'))
        self.assert_unresolved(self.check_selected(self.manifest, bundle), 'evidence-closure-integrity')

    def test_bundle_must_reference_exact_manifest_and_members_in_order(self):
        for change in ({'manifest': ref('Fixture Assembler', 'another-manifest')},
                       {'members': tuple(reversed(self.bundle.members))}, {'members': self.bundle.members[:1]}):
            with self.subTest(change=change):
                bundle = sealed(replace(self.bundle, **change))
                self.assert_unresolved(self.check_selected(self.manifest, bundle), 'evidence-bundle-member-order')

    def test_member_identity_is_unique_even_across_revisions(self):
        same_identity = replace(self.payloads[0].reference, revision='2')
        manifest, bundle = self.wrap((self.items[0], replace(self.items[1], reference=same_identity)))
        self.assert_unresolved(self.check_selected(manifest, bundle), 'evidence-duplicate-member')

    def test_actual_member_set_reference_type_and_bytes_are_checked(self):
        first, second = self.payloads
        for supplied, reason in (
            ((first,), 'evidence-member-closure'), ((first, second, first), 'evidence-member-closure'),
            ((second, first), 'evidence-member-reference'),
            ((replace(first, reference=ref('Other Producer', 'first')), second), 'evidence-member-reference'),
            ((replace(first, content=bytearray(first.content)), second), 'evidence-member-input'),
            ((replace(first, content=b'proof-Z'), second), 'evidence-member-integrity'),
            ((replace(first, content=first.content + b'!'), second), 'evidence-member-integrity'),
        ):
            with self.subTest(reason=reason):
                self.assert_unresolved(self.check(payloads=supplied), reason)

    def test_context_gap_and_closed_validity_boundary_fail_closed(self):
        for now in (False, 9, 30):
            with self.subTest(now=now):
                self.assert_unresolved(self.check(now=now), 'evidence-item-validity')
        for change, reason in (
            ({'subject': ref('Contract revision authority', 'other-subject')}, 'evidence-item-subject'),
            ({'gaps': ('source-proof-missing',)}, 'evidence-item-gap'),
        ):
            with self.subTest(change=change):
                manifest, bundle = self.wrap((replace(self.items[0], **change), self.items[1]))
                self.assert_unresolved(self.check_selected(manifest, bundle), reason)
