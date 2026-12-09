from dataclasses import replace
import unittest

from . import endpoint_authority as authority
from . import merge_admissions as merge
from . import test_context_disclosure as disclosure_fixtures
from . import test_merge_admissions as refs


class EndpointAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.context = disclosure_fixtures.ContextDisclosureTests()
        self.context.setUp()
        self.fixture = self.context.fixture
        action = self.fixture.action
        request, lease = action.merge.request, action.merge.lease
        self.binding = merge.Source(lease.holder_binding, refs.ref(merge.RESOURCE, 'SourceCut', 'binding-cut'))
        self.policy = refs.ref(merge.AUTHORIZATION, 'HolderAuthenticationPolicy', 'holder-policy')
        self.observations = dict(zip(
            ('assignment', 'work-admission', 'lease-use'), self.fixture.records,
        ))
        self.observations['holder-binding'] = authority.HolderBindingObservation(
            self.binding, lease, action.scope, request.originating_run, request.ownership_generation,
            self.policy, 'current',
        )
        self.observations['endpoint'] = authority.EndpointObservation(
            action, self.fixture.endpoint.installations[0], lease.holder, self.binding, self.policy, 'authenticated',
        )
        self.sources = self.context.sources
        self.checks = []
        self.access = authority.EndpointAccess(
            self.binding, self.policy, 15, self.read_trust, self.observe, self.sources.verify,
        )

    def read_trust(self, owner, action):
        self.assertEqual(action, self.fixture.action)
        return self.sources.read_trust(owner, self.context.query)

    def observe(self, check):
        self.checks.append(check)
        digest = authority.observation_digest(self.observations[check.role])
        message = authority.authority_message(check, digest)
        return authority.AuthorityProof(digest, self.sources.sign(check.trust.material, message))

    def compare(self, **changes):
        return self.context.compare(**{'endpoint_access': self.access, **changes})

    def assert_unresolved(self, **changes):
        result = self.compare(**changes)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-endpoint-authority'))

    def test_original_owners_and_endpoint_confirm_the_same_merge(self):
        self.assertEqual(self.compare().state, 'revalidated')
        self.assertEqual([check.role for check in self.checks], list(self.observations))
        self.assertEqual([check.source.subject.issuer for check in self.checks], [
            merge.CONTEXT, merge.EXECUTION, merge.RESOURCE, merge.RESOURCE,
            self.fixture.action.endpoint.issuer,
        ])
        self.assertEqual(len({check.challenge for check in self.checks}), len(self.checks))
        self.assertTrue(all(check.action == self.fixture.action for check in self.checks))

    def test_current_source_drift_blocks_matching_caller_observations(self):
        changes = (
            ('assignment', {'state': 'revoked'}),
            ('work-admission', {'state': 'unknown'}),
            ('lease-use', {'state': 'reconciled'}),
            ('holder-binding', {'state': 'superseded'}),
        )
        for role, fields in changes:
            with self.subTest(role=role):
                original = self.observations[role]
                self.observations[role] = replace(original, **fields)
                self.assert_unresolved()
                self.assertEqual(self.checks[-1].role, role)
                self.observations[role] = original

    def test_matching_holder_label_cannot_replace_authentication(self):
        original = self.observations['endpoint']
        self.observations['endpoint'] = replace(original, state='unknown')
        self.assert_unresolved()
        self.assertEqual(self.checks[-1].role, 'endpoint')

    def test_holder_binding_independently_checks_run_ownership_and_policy(self):
        binding = self.observations['holder-binding']
        for fields in (
            {'originating_run': replace(binding.originating_run, revision='other')},
            {'ownership_generation': binding.ownership_generation + 1},
            {'authentication_policy': replace(binding.authentication_policy, revision='other')},
            {'scope': replace(binding.scope, endpoints=binding.scope.endpoints[:1])},
        ):
            with self.subTest(fields=fields):
                self.observations['holder-binding'] = replace(binding, **fields)
                self.assert_unresolved()
                self.assertEqual(self.checks[-1].role, 'holder-binding')

    def test_endpoint_attests_its_own_action_and_installation(self):
        original = self.observations['endpoint']
        for fields in (
            {'action': replace(original.action, sequence=original.action.sequence + 1)},
            {'installation': self.fixture.endpoint.installations[1]},
            {'holder_binding': replace(self.binding, cut=replace(self.binding.cut, revision='old'))},
            {'authenticated_holder': replace(original.authenticated_holder, revision='other')},
        ):
            with self.subTest(fields=fields):
                self.observations['endpoint'] = replace(original, **fields)
                self.assert_unresolved()
                self.assertEqual(self.checks[-1].role, 'endpoint')

    def test_wrong_owner_signature_and_earlier_challenge_are_rejected(self):
        def wrong_owner(check):
            expected = self.observe(check)
            foreign = replace(check.trust.material, issuer='Unrelated Authority')
            message = authority.authority_message(check, expected.payload_digest)
            return replace(expected, proof=self.sources.sign(foreign, message))

        self.assert_unresolved(endpoint_access=replace(self.access, observe=wrong_owner))
        earlier = []

        def save(check):
            result = self.observe(check)
            earlier.append(result)
            return result

        self.assertEqual(self.compare(endpoint_access=replace(self.access, observe=save)).state, 'revalidated')
        self.assert_unresolved(endpoint_access=replace(self.access, observe=lambda _: earlier[0]))

    def test_missing_owner_and_drifted_trust_fail_closed(self):
        self.assert_unresolved(endpoint_access=replace(self.access, observe=lambda _: None))
        self.checks.clear()

        def read_trust(owner, action):
            selected = self.read_trust(owner, action)
            if len(self.checks) == len(self.observations):
                return replace(selected, state='revoked')
            return selected

        self.assert_unresolved(endpoint_access=replace(self.access, read_trust=read_trust))
        self.assertEqual(len(self.checks), len(self.observations))

    def test_holder_proof_cannot_override_denied_authorization_or_new_fence(self):
        self.assertEqual(self.compare(decision=replace(self.fixture.decision, outcome='denied')).state, 'blocked')
        fence, installations = self.fixture.endpoint.later_fence()
        self.assertEqual(self.compare(fence=fence, installations=installations).reason, 'workspace-fenced-action')
        self.assertEqual(self.checks, [])

    def test_final_authority_checks_follow_the_protected_source_rechecks(self):
        def observe(check):
            self.assertEqual(len(self.context.confirmations), 2)
            return self.observe(check)

        access = replace(self.access, observe=observe)
        self.assertEqual(self.compare(endpoint_access=access).state, 'revalidated')
        self.checks.clear()
        missing_source = replace(self.context.access, confirm_source=lambda _: None)
        self.assertEqual(self.compare(endpoint_access=access, safety_reads=missing_source).reason,
                         'workspace-safety-source-reads')
        self.assertEqual(self.checks, [])
