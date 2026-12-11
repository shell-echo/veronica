from dataclasses import replace
import hashlib
import unittest

from . import merge_admissions as merge
from . import safety_source_access as reads
from . import test_content_safety_store as store_fixtures
from . import test_merge_admissions as refs
from . import test_safety_source_access as source_fixtures


class ContextDisclosureTests(unittest.TestCase):
    def setUp(self):
        self.sources = source_fixtures.SafetySourceReadTests()
        self.sources.setUp()
        self.fixture = self.sources.fixture

        # Populate the BP01 source from its own records before making any read.
        original = self.fixture.endpoint.action.merge.request
        contributions = self.fixture.make_context(original, cross_workspace=False).contributions
        scope = replace(original, contribution_cuts=tuple(item.cut for item in contributions))
        context = self.fixture.make_safety_context(scope)
        self.query = reads.ContextReadRequest(
            self.fixture.action, refs.ref('Environment Authority', 'EnvironmentRevision', 'merge-environment'),
            (context.precedence, *(role.source for role in context.roles)),
            15, scope.actor, self.fixture.action.endpoint,
        )
        self.bp01 = {self.query: (context, 'current', contributions)}
        self.confirmations = []
        self.access = replace(self.sources.access, read_source=self.read_source,
                              confirm_source=self.confirm_source)

    def confirm_source(self, check, payload=None):
        self.confirmations.append(check)
        if payload is None:
            if type(check.request) is reads.ContextReadRequest:
                payload = reads.context_contribution_payload(*self.bp01[check.request])
            else:
                payload = self.sources.evidence_payloads[check.disclosure.subject.issuer]
        digest = 'sha256:' + hashlib.sha256(payload).hexdigest()
        proof = self.sources.sign(check.trust.material, reads.source_confirmation_message(check, digest))
        return reads.SourceConfirmation(digest, proof)

    def read_source(self, query, disclosure, admission_checkpoint, trust_checkpoint):
        if type(query) is not reads.ContextReadRequest:
            return self.sources.read_source(query, disclosure, admission_checkpoint, trust_checkpoint)
        self.sources.calls.append(merge.CONTEXT)
        payload = reads.context_contribution_payload(*self.bp01[query])
        response = reads.ReadResponse(disclosure, admission_checkpoint, trust_checkpoint, payload, b'')
        trust = self.sources.read_trust(merge.CONTEXT, query)
        return replace(response, proof=self.sources.sign(trust.material, reads.source_message(query, response, trust)))

    def compare(self, **changes):
        options = dict(require_context_disclosure=True, safety_reads=self.access)
        options.update(changes)
        return self.fixture.compare(**options)

    def assert_read_unresolved(self, **options):
        result = self.compare(**options)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-safety-source-reads'))

    def test_one_bp01_query_provides_the_exact_contribution_and_role_records(self):
        result = self.compare()
        self.assertEqual(result.reason, 'workspace-merge-preconditions')
        self.assertEqual(self.sources.calls, [merge.CONTEXT, 'Content Safety Authority'])
        self.assertEqual([check.disclosure.subject.issuer for check in self.confirmations], self.sources.calls)
        self.assertNotEqual(self.confirmations[0].challenge, self.confirmations[1].challenge)

    def test_expanded_context_read_composes_with_the_committed_safety_head(self):
        authority = store_fixtures.ContentSafetyStoreTests()
        authority.setUp()
        _, store = authority.open_store()
        self.addCleanup(authority.doCleanups)
        first = store.apply('initial', **authority.command(), predecessor=None)
        original = self.fixture.handling_predicates[-1]
        selection = replace(original.selection, source=first.source)
        selected = replace(original, selection=selection)

        def read_source(query, disclosure, admission_checkpoint, trust_checkpoint):
            if type(query) is reads.ContextReadRequest:
                return self.read_source(query, disclosure, admission_checkpoint, trust_checkpoint)
            payload = store.read_head_payload(query)
            owner = first.source.subject.issuer
            self.sources.calls.append(owner)
            trust = self.sources.read_trust(owner, query)
            response = reads.ReadResponse(disclosure, admission_checkpoint, trust_checkpoint, payload, b'')
            return replace(response, proof=self.sources.sign(trust.material, reads.source_message(query, response, trust)))

        def confirm_source(check):
            if type(check.request) is reads.ContextReadRequest:
                return self.confirm_source(check)
            return self.confirm_source(check, store.read_head_payload(check.request))

        access = replace(self.access, read_source=read_source, confirm_source=confirm_source)
        result = self.fixture.compare_content_safety(
            selected, rebind=True, require_context_disclosure=True, safety_reads=access,
        )
        self.assertEqual(result.state, 'revalidated')
        self.assertEqual(self.sources.calls, [merge.CONTEXT, first.source.subject.issuer])
        self.sources.calls.clear()

        store.apply('successor', **authority.command('r2', outcome='denied'), predecessor=first.source.subject)
        stale = self.fixture.compare_content_safety(
            selected, rebind=True, require_context_disclosure=True, safety_reads=access,
        )
        self.assertEqual((stale.state, stale.reason), ('unresolved', 'workspace-safety-source-reads'))
        self.assertEqual(self.sources.calls, [merge.CONTEXT])

    def test_valid_role_and_precedence_do_not_hide_wrong_source_head(self):
        context, state, contributions = self.bp01[self.query]
        first, *rest = contributions
        changed = replace(first, head=replace(first.head, revision='wrong-source-head'))
        self.bp01[self.query] = (context, state, (changed, *rest))

        self.assert_read_unresolved()
        self.assertEqual(self.sources.calls, [merge.CONTEXT])
        self.sources.calls.clear()
        legacy = self.compare(require_context_disclosure=False, safety_reads=self.sources.access)
        self.assertEqual(legacy.state, 'revalidated')

    def test_signed_contribution_scope_and_cover_are_exact(self):
        context, state, contributions = self.bp01[self.query]
        first, *rest = contributions
        wrong_cut = replace(first, cut=replace(first.cut, revision='foreign-cut'))
        for changed in ((wrong_cut, *rest), tuple(rest), (*contributions, first), contributions[::-1]):
            with self.subTest(contributions=changed):
                self.bp01[self.query] = (context, state, changed)
                self.assert_read_unresolved()
                self.assertEqual(self.sources.calls, [merge.CONTEXT])
                self.sources.calls.clear()

    def test_signed_role_precedence_and_current_state_are_exact(self):
        context, state, contributions = self.bp01[self.query]
        first, *rest = context.roles
        wrong_role = replace(context, roles=(replace(first, role='instruction'), *rest))
        wrong_precedence = replace(context, precedence=replace(
            context.precedence, cut=replace(context.precedence.cut, revision='old-cut'),
        ))
        for observed, observed_state in ((wrong_role, state), (wrong_precedence, state), (context, 'superseded')):
            with self.subTest(context=observed, state=observed_state):
                self.bp01[self.query] = (observed, observed_state, contributions)
                self.assert_read_unresolved()
                self.assertEqual(self.sources.calls, [merge.CONTEXT])
                self.sources.calls.clear()

    def test_missing_required_source_has_no_legacy_fallback(self):
        self.assert_read_unresolved(safety_reads=None)
        self.assertEqual(self.sources.calls, [])
        self.bp01.clear()
        self.assert_read_unresolved()
        self.assertEqual(self.sources.calls, [merge.CONTEXT])

    def test_context_disclosure_must_pass_its_own_admission_before_reading(self):
        def admission(query):
            records = self.sources.admission(query)
            if type(query) is reads.ContextReadRequest:
                return (*records[:-1], replace(records[-1], outcome='denied'))
            return records

        self.assert_read_unresolved(safety_reads=replace(self.access, read_admission=admission))
        self.assertEqual(self.sources.calls, [])

    def test_context_trust_drift_after_read_blocks_the_combination(self):
        def trust(owner, query):
            original = self.sources.read_trust(owner, query)
            if owner == merge.CONTEXT and self.sources.calls:
                return replace(original, state='unknown')
            return original

        self.assert_read_unresolved(safety_reads=replace(self.access, read_trust=trust))
        self.assertEqual(self.sources.calls, [merge.CONTEXT])

    def test_legacy_context_response_cannot_satisfy_expanded_disclosure(self):
        self.assert_read_unresolved(safety_reads=replace(self.access, read_source=self.sources.read_source))
        self.assertEqual(self.sources.calls, [merge.CONTEXT])

    def test_expanded_read_requires_source_confirmation_before_disclosing(self):
        self.assert_read_unresolved(safety_reads=replace(self.access, confirm_source=None))
        self.assertEqual(self.sources.calls, [])

    def test_confirmation_from_an_earlier_comparison_cannot_be_replayed(self):
        saved = []

        def capture(check):
            result = self.confirm_source(check)
            saved.append(result)
            return result

        self.assertEqual(self.compare(safety_reads=replace(self.access, confirm_source=capture)).state, 'revalidated')
        self.assert_read_unresolved(safety_reads=replace(self.access, confirm_source=lambda _: saved[0]))
        self.assertEqual(len(self.sources.calls), 4)

    def test_one_authoritys_confirmation_cannot_answer_for_the_other(self):
        earlier = None

        def substitute(check):
            nonlocal earlier
            if earlier is None:
                earlier = self.confirm_source(check)
                return earlier
            digest = self.confirm_source(check).payload_digest
            return replace(earlier, payload_digest=digest)

        self.assert_read_unresolved(safety_reads=replace(self.access, confirm_source=substitute))
        self.assertEqual(len(self.confirmations), 2)

    def test_confirmation_does_not_accept_a_signed_different_payload(self):
        def wrong_payload(check):
            if type(check.request) is reads.ContextReadRequest:
                return self.confirm_source(check, b'different native payload')
            return self.confirm_source(check)

        self.assert_read_unresolved(safety_reads=replace(self.access, confirm_source=wrong_payload))
        self.assertEqual(len(self.confirmations), 1)

    def test_trust_is_rechecked_after_both_confirmations(self):
        def trust(owner, query):
            value = self.sources.read_trust(owner, query)
            if len(self.confirmations) == 2:
                return replace(value, state='unknown')
            return value

        self.assert_read_unresolved(safety_reads=replace(self.access, read_trust=trust))
        self.assertEqual(len(self.confirmations), 2)

    def test_old_bp01_response_cannot_verify_at_a_later_observation(self):
        saved = []

        def capture(*args):
            response = self.read_source(*args)
            saved.append(response)
            return response

        self.assertEqual(self.compare(safety_reads=replace(self.access, read_source=capture)).state, 'revalidated')
        self.fixture.safety_evidence = replace(self.fixture.safety_evidence, observed_at=16)
        self.assert_read_unresolved(safety_reads=replace(self.access, read_source=lambda *_: saved[0]))

    def test_required_disclosure_profile_rejects_inapplicable_content_safety(self):
        self.fixture.prepare_handling(self.fixture.action.merge.request, content_safety=False)
        result = self.compare(safety_reads=None)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-content-safety'))
        self.assertEqual(self.sources.calls, [])
