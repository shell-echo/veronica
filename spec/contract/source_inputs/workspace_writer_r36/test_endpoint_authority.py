from dataclasses import replace
import hmac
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
        self.observations['assignment'] = authority.AssignmentAuthorityObservation(
            self.fixture.records[0], self.policy,
        )
        self.observations['holder-binding'] = authority.HolderBindingObservation(
            self.binding, lease, action.scope, request.originating_run, request.ownership_generation,
            self.policy, 'current',
        )
        self.observations['endpoint'] = authority.EndpointObservation(
            action, self.fixture.endpoint.installations[0], lease.holder, self.binding, self.policy, 'authenticated',
        )
        self.sources = self.context.sources
        self.checks = []
        self.endpoint_material = self.material_for(action.endpoint)
        self.access = authority.EndpointAccess(
            self.binding, self.policy, action.endpoint, self.endpoint_material, 15,
            self.read_trust, self.observe, self.verify,
        )

    @staticmethod
    def material_for(endpoint):
        return refs.ref(endpoint.issuer, 'SourceVerificationMaterial',
                        'signature-key-' + endpoint.identity.local_identity)

    @staticmethod
    def sign(material, message):
        key = repr(material).encode('utf-8')
        return hmac.digest(key, message, 'sha256')

    def verify(self, material, message, proof):
        return hmac.compare_digest(self.sign(material, message), proof)

    def read_trust(self, owner, action):
        self.assertEqual(action, self.fixture.action)
        trust = self.sources.read_trust(owner, self.context.query)
        return replace(trust, material=self.endpoint_material) if owner == action.endpoint.issuer else trust

    def observe(self, check):
        self.checks.append(check)
        digest = authority.observation_digest(self.observations[check.role])
        message = authority.authority_message(check, digest)
        return authority.AuthorityProof(digest, self.sign(check.trust.material, message))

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
                if role == 'assignment':
                    self.observations[role] = replace(original, assignment=replace(original.assignment, **fields))
                else:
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

    def test_bp04_and_endpoint_cannot_replace_the_assignment_policy(self):
        new_policy = replace(self.policy, revision='r2')
        for role in ('holder-binding', 'endpoint'):
            self.observations[role] = replace(self.observations[role], authentication_policy=new_policy)
        self.assert_unresolved(endpoint_access=replace(self.access, authentication_policy=new_policy))
        self.assertEqual([check.role for check in self.checks], ['assignment'])

    def test_other_endpoint_of_same_owner_cannot_supply_the_material(self):
        second = self.fixture.endpoint.second
        self.assertEqual(second.issuer, self.fixture.action.endpoint.issuer)
        other_material = self.material_for(second)

        def read_trust(owner, action):
            trust = self.read_trust(owner, action)
            return replace(trust, material=other_material) if owner == second.issuer else trust

        self.assert_unresolved(endpoint_access=replace(self.access, read_trust=read_trust))
        self.assertEqual(self.checks, [])
        self.assert_unresolved(endpoint_access=replace(self.access, endpoint=second, endpoint_material=other_material))
        self.assertEqual(self.checks, [])

        def observe(check):
            result = self.observe(check)
            if check.role != 'endpoint':
                return result
            message = authority.authority_message(check, result.payload_digest)
            return replace(result, proof=self.sign(other_material, message))

        self.assert_unresolved(endpoint_access=replace(self.access, observe=observe))
        self.assertEqual(self.checks[-1].role, 'endpoint')

    def test_wrong_owner_signature_and_earlier_challenge_are_rejected(self):
        def wrong_owner(check):
            expected = self.observe(check)
            foreign = replace(check.trust.material, issuer='Unrelated Authority')
            message = authority.authority_message(check, expected.payload_digest)
            return replace(expected, proof=self.sign(foreign, message))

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

    def test_endpoint_authority_profile_requires_expanded_disclosure(self):
        result = self.compare(require_context_disclosure=False, safety_reads=None)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-endpoint-source-profile'))
        self.assertEqual(self.checks, [])
