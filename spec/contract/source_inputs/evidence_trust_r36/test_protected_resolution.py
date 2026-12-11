from dataclasses import replace
import unittest
from unittest.mock import Mock

from . import test_inline_closure
from .current_verification import AuthorizationObservation, HandlingObservation, ReadRequest
from .model import Evidence
from .protected_resolution import ProtectedBundle, ProtectedEntry, ResolutionFrame, ResolvedMember, protected_digest, resolve_protected
from .test_model import ref


def seal(bundle):
    return replace(bundle, reference=replace(bundle.reference, digest=protected_digest(bundle)))


class ProtectedResolution(unittest.TestCase):
    def setUp(self):
        self.inline = test_inline_closure.InlineClosure()
        self.inline.setUp()
        self.reader = ref('Lineage Authority', 'reader')
        self.lineage = ref('Lineage Authority', 'lineage')
        self.bp03 = ref('BP03 Authorization Authority', 'policy')
        self.entries = tuple(ProtectedEntry(item.reference, ref('Fixture Source', 'locator-' + item.reference.identity),
                                            'protected-content', self.bp03) for item in self.inline.items)
        self.bundle = seal(ProtectedBundle(ref('Fixture Packager', 'bundle-protected'),
                                           self.inline.manifest.reference, self.entries))
        selected_ref = replace(ref('Fixture Packager', 'bundle-protected'),
                               digest='sha256:82d85abcbbdda29daf3603d806ab45025c9649d43135d1f922585aaa006a354a')
        self.selected_bundle = ProtectedBundle(selected_ref, self.inline.selected_manifest.reference, self.entries)
        self.frames = tuple(self.frame(item, entry) for item, entry in zip(self.inline.items, self.entries))
        self.load = Mock(side_effect=self.resolve)

    def frame(self, item, entry):
        evaluation = self.inline.evaluation
        evidence = Evidence(item.reference, 'member', item.producer, evaluation.definition,
                            evaluation.subject, item.execution, evaluation.scope)
        request = ReadRequest(
            ref('Fixture Runner', 'read-' + item.reference.identity), self.reader, self.lineage,
            'resolve-evidence-artifact', 'gate-evidence', entry.representation, 'local-runner',
            ref('Fixture Environment', 'consumer-environment'), evidence, entry.locator, self.bundle.reference.digest,
        )
        handling = HandlingObservation(ref('Data Handling Authority', 'handling-' + item.reference.identity),
                                       request, 20, 22, 'allowed')
        authorization = AuthorizationObservation(ref('BP03 Authorization Authority', 'oad-' + item.reference.identity),
                                                 request, handling.reference, self.bp03, 20, 22, 'allowed')
        return ResolutionFrame(request, handling, handling, authorization, authorization)

    def resolve(self, request, handling, authorization):
        for frame, payload in zip(self.frames, self.inline.payloads):
            if frame.request == request:
                self.assertEqual((handling, authorization), (frame.handling.reference, frame.authorization.reference))
                return ResolvedMember(request.verification, request.representation, payload)
        raise KeyError(request.reference)

    def check(self, **changes):
        args = dict(expected_manifest=self.inline.selected_manifest, observed_manifest=self.inline.manifest,
                    expected_bundle=self.selected_bundle, observed_bundle=self.bundle, frames=self.frames,
                    reader=self.reader, lineage=self.lineage, now=20, load=self.load)
        args.update(changes)
        return resolve_protected(**args)

    def assert_unresolved(self, result, reason):
        self.assertEqual((result.state, result.reason), ('unresolved', reason))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_exact_read_requests_resolve_in_selected_order(self):
        result = self.check()
        self.assertEqual((result.state, result.reason), ('revalidated', 'evidence-protected-resolution-fixture-only'))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        self.assertEqual([call.args[0] for call in self.load.call_args_list], [frame.request for frame in self.frames])

    def test_bundle_selection_integrity_and_order_block_before_resolving(self):
        first, second = self.entries
        altered = replace(self.bundle, entries=(replace(first, locator=ref('Fixture Source', 'different-locator')), second))
        self.assert_unresolved(self.check(observed_bundle=seal(altered)), 'evidence-protected-selection')
        self.assert_unresolved(self.check(expected_bundle=altered, observed_bundle=altered), 'evidence-protected-integrity')
        reordered = seal(replace(self.bundle, entries=(second, first)))
        self.assert_unresolved(self.check(expected_bundle=reordered, observed_bundle=reordered), 'evidence-protected-order')
        self.load.assert_not_called()

    def test_later_denied_or_wrong_authorization_blocks_all_resolver_calls(self):
        first, second = self.frames
        denied = replace(second.handling, outcome='denied')
        bad = replace(second, selected_handling=denied, handling=denied)
        self.assert_unresolved(self.check(frames=(first, bad)), 'verification-read-handling')
        wrong = replace(second.authorization, handling=first.handling.reference)
        bad = replace(second, selected_authorization=wrong, authorization=wrong)
        self.assert_unresolved(self.check(frames=(first, bad)), 'verification-read-authorization')
        self.load.assert_not_called()

    def test_wrong_consumer_locator_representation_or_action_blocks_even_with_matching_observations(self):
        first, second = self.frames
        for change in (
            {'reader': ref('Lineage Authority', 'other-reader')}, {'lineage': ref('Lineage Authority', 'other-lineage')},
            {'verification': first.request.verification}, {'representation': 'other-content'},
            {'action': 'verify-artifact-proof'}, {'checkpoint': self.inline.bundle.reference.digest},
        ):
            with self.subTest(change=change):
                request = replace(second.request, **change)
                handling = replace(second.handling, request=request)
                authorization = replace(second.authorization, request=request)
                bad = ResolutionFrame(request, handling, handling, authorization, authorization)
                self.assert_unresolved(self.check(frames=(first, bad)), 'evidence-protected-context')
        self.load.assert_not_called()

    def test_resolver_failures_remain_unresolved(self):
        for failure in (KeyError('missing'), OSError('unavailable'), None):
            with self.subTest(failure=failure):
                loader = Mock(side_effect=[failure])
                self.assert_unresolved(self.check(load=loader), 'evidence-protected-unavailable')
                loader.assert_called_once()

    def test_reused_request_or_decision_revision_blocks_before_loading(self):
        first, second = self.frames
        for kind in ('request', 'handling', 'authorization'):
            for changed_digest in (False, True):
                with self.subTest(kind=kind, changed_digest=changed_digest):
                    reference = getattr(first, kind).reference
                    if changed_digest:
                        reference = replace(reference, digest='sha256:' + 'a' * 64)
                    request = replace(second.request, reference=reference) if kind == 'request' else second.request
                    handling = replace(second.handling, request=request,
                                       reference=reference if kind == 'handling' else second.handling.reference)
                    authorization = replace(second.authorization, request=request, handling=handling.reference,
                                            reference=reference if kind == 'authorization' else second.authorization.reference)
                    rebound = ResolutionFrame(request, handling, handling, authorization, authorization)
                    self.assert_unresolved(self.check(frames=(first, rebound)), 'evidence-protected-read-reference-conflict')
        self.load.assert_not_called()

    def test_locator_and_representation_cannot_name_two_members(self):
        first, second = self.entries
        bundle = seal(replace(self.bundle, entries=(first, replace(second, locator=first.locator))))
        self.assert_unresolved(self.check(expected_bundle=bundle, observed_bundle=bundle),
                               'evidence-protected-locator-conflict')
        self.load.assert_not_called()

    def test_locator_digest_is_shared_across_distinct_representations(self):
        first, second = self.entries
        second = replace(second, locator=first.locator, representation='protected-projection')
        self.bundle = seal(replace(self.bundle, entries=(first, second)))
        self.frames = tuple(self.frame(item, entry) for item, entry in zip(self.inline.items, self.bundle.entries))
        result = self.check(expected_bundle=self.bundle)
        self.assertEqual((result.state, result.reason), ('revalidated', 'evidence-protected-resolution-fixture-only'))
        self.assertEqual(self.load.call_count, 2)
        self.load.reset_mock()

        other_digest = replace(first.locator, digest='sha256:' + 'a' * 64)
        conflicting = seal(replace(self.bundle, entries=(first, replace(second, locator=other_digest))))
        self.assert_unresolved(self.check(expected_bundle=conflicting, observed_bundle=conflicting),
                               'evidence-protected-locator-conflict')
        self.load.assert_not_called()

    def test_returned_identity_representation_length_and_digest_are_checked(self):
        first, second = self.inline.payloads
        result = ResolvedMember(self.entries[0].locator, self.entries[0].representation, first)
        for change, reason in (
            ({'locator': self.entries[1].locator}, 'evidence-protected-response'),
            ({'representation': 'other-content'}, 'evidence-protected-response'),
            ({'payload': second}, 'evidence-member-reference'),
            ({'payload': replace(first, content=b'wrong-A')}, 'evidence-member-integrity'),
            ({'payload': replace(first, content=b'short')}, 'evidence-member-integrity'),
        ):
            with self.subTest(change=change):
                loader = Mock(return_value=replace(result, **change))
                self.assert_unresolved(self.check(load=loader), reason)
                loader.assert_called_once()
