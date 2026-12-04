from dataclasses import replace
import unittest

from .declaration import (
    Claim, CutDescription, DescriptionClaim, EnvironmentRevision, Gap, IdentityClaim,
    OperationalOwnerClaim, ReferenceClaim, SourceCuts, SourceReference,
    ValidityClaim, VersionIdentity, compare_declarations, declaration_digest,
)
from .test_restricted_test import ref


def source(kind, owner, identity, revision='1'):
    return SourceReference(kind, owner, identity, revision, ref(owner, identity).digest)


def seal(value):
    return replace(value, reference=replace(value.reference, digest=declaration_digest(value)))


class DeclarationTest(unittest.TestCase):
    def setUp(self):
        contract = source('ContractRevision', 'Contract revision authority', 'contract')
        lock = source('ApplicationDependencyLockRevision', 'Application dependency-lock authority', 'lock')
        baseline = source('ApplicationBaselineRevision', 'Application baseline authority', 'baseline')
        integration = source('PlatformIntegrationRevision', 'Application integration authority', 'integration')
        deployment = source('DeploymentRevision', 'Deployment configuration authority', 'deployment')
        lifecycle = source('FixtureLifecycle', 'BP02 fixture lifecycle authority', 'activation')
        policy = source('FixturePolicy', 'BP03 fixture policy authority', 'policy')
        self.resource = source('FixtureResourceObservation', 'BP04 fixture resource authority', 'resource', None)
        claims = (
            Claim('platform', IdentityClaim((VersionIdentity('Fixture platform', 'platform', '1'),), (lock,))),
            Claim('toolchain', IdentityClaim((VersionIdentity('Fixture toolchain', 'toolchain', '1'),), (lock,))),
            Claim('build', IdentityClaim((VersionIdentity('Fixture build', 'build', '1'),), (baseline,))),
            Claim('dependencies', IdentityClaim((VersionIdentity('Fixture dependencies', 'dependencies', '1'),),
                                                (lock, contract))),
            Claim('components', IdentityClaim((VersionIdentity('Fixture component', 'component', '1'),),
                                              (baseline, integration))),
            Claim('configuration', ReferenceClaim((deployment,))),
            Claim('activation', ReferenceClaim((lifecycle,))),
            Claim('isolation_policy', ReferenceClaim((policy,))),
            Claim('network_policy', ReferenceClaim((policy,))),
            Claim('file_policy', ReferenceClaim((policy,))),
            Claim('data_policy', ReferenceClaim((policy,))),
            Claim('resource_limits', ReferenceClaim((self.resource,))),
            Claim('resource_classes', ReferenceClaim((self.resource,))),
            Claim('clock_interfaces', ReferenceClaim((integration,))),
            Claim('observation_interfaces', ReferenceClaim((integration,))),
            Claim('topology', DescriptionClaim('one local fixture node', (self.resource,))),
            Claim('failure_domains', DescriptionClaim('one fixture fault domain', (self.resource,))),
            Claim('operational_owner', OperationalOwnerClaim('Fixture principal authority', 'operator', (baseline,))),
            Claim('validity', ValidityClaim(2, 12, (deployment,))),
        )
        cuts = tuple(SourceCuts(item, (CutDescription(
            'fixture-cut', source('FixtureCut', item.owner, item.identity + '-cut', None)),))
                     for item in (baseline, lock, contract, deployment, lifecycle, policy, self.resource, integration))
        self.declaration = seal(EnvironmentRevision(
            ref('BP05 Assessment Environment Authority', 'environment'), 'assessment',
            'tenant', 'principal', ('lineage',), claims, cuts))

    def change_claim(self, name, value):
        claims = tuple(Claim(claim.name, value) if claim.name == name else claim
                       for claim in self.declaration.claims)
        return seal(replace(self.declaration, claims=claims))

    def check(self, value, expected, *, observed=None, now=5):
        result = compare_declarations(value, value if observed is None else observed, now=now)
        self.assertEqual(result.reason, 'environment-declaration-' + expected)
        self.assertEqual(result.state, 'revalidated' if expected == 'fixture-only' else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_typed_fields_and_every_declared_source_compare(self):
        self.check(self.declaration, 'fixture-only')
        self.assertEqual(len(self.declaration.claims), 19)
        self.assertEqual(len(self.declaration.source_cuts), 8)
        self.assertIsNone(self.declaration.source_cuts[-2].source.revision)

    def test_every_group_is_required_and_each_gap_is_explicit(self):
        for index, claim in enumerate(self.declaration.claims):
            with self.subTest(claim=claim.name):
                missing = self.declaration.claims[:index] + self.declaration.claims[index + 1:]
                self.check(seal(replace(self.declaration, claims=missing)), 'claims')
                unavailable = self.change_claim(claim.name, Gap('unavailable'))
                retained = {item.source for item in unavailable.source_cuts}
                if claim.name == 'activation' or claim.name == 'dependencies':
                    retained.remove(unavailable.source_cuts[4 if claim.name == 'activation' else 2].source)
                cuts = tuple(item for item in unavailable.source_cuts if item.source in retained)
                self.check(seal(replace(unavailable, source_cuts=cuts)), 'claim-gap')
                self.assertNotEqual(unavailable.reference.digest, self.declaration.reference.digest)

    def test_all_gaps_keep_an_empty_known_source_set(self):
        gaps = tuple(Claim(claim.name, Gap('unknown')) for claim in self.declaration.claims)
        self.check(seal(replace(self.declaration, claims=gaps, source_cuts=())), 'claim-gap')

    def test_claim_rejects_wrong_shape_and_unstructured_policy_value(self):
        self.check(self.change_claim('configuration', ReferenceClaim(())), 'claims')
        self.check(self.change_claim('isolation_policy', 'policy-plaintext'), 'claims')
        self.check(self.change_claim('topology', DescriptionClaim('invalid\ntext', (self.resource,))), 'claims')
        self.check(self.change_claim('validity', ValidityClaim(12, 2, (self.resource,))), 'claims')

    def test_reference_value_and_append_observation_are_in_exact_closure(self):
        cuts = self.declaration.source_cuts
        for modified in (cuts[:-1], cuts[:3] + cuts[4:], cuts[:-2] + cuts[-1:], cuts + cuts[:1],
                         cuts[:-1] + cuts[:1], tuple(reversed(cuts))):
            self.check(seal(replace(self.declaration, source_cuts=modified)), 'source-closure')
        extra = SourceCuts(source('FixtureUnknownSource', 'Fixture source', 'unknown'), cuts[0].cuts)
        self.check(seal(replace(self.declaration, source_cuts=cuts + (extra,))), 'source-closure')

    def test_cut_gap_and_cut_identity_drift_are_distinct(self):
        cuts = self.declaration.source_cuts
        missing_cut = replace(cuts[-1], cuts=(CutDescription(Gap('encoding unavailable'), Gap('cut unavailable')),))
        self.check(seal(replace(self.declaration, source_cuts=cuts[:-1] + (missing_cut,))), 'cut-gap')
        cut = cuts[-1].cuts[0]
        self.check(seal(replace(self.declaration, source_cuts=cuts[:-1] + (replace(cuts[-1], cuts=(cut, cut)),))),
                   'source-closure')
        changed_cut = replace(cuts[-1], cuts=(replace(cut, reference=replace(cut.reference, identity='different-cut')),))
        changed = replace(self.declaration, source_cuts=cuts[:-1] + (changed_cut,))
        self.check(changed, 'digest')
        self.check(self.declaration, 'selection', observed=seal(changed))

    def test_missing_cut_details_can_coexist_with_a_known_cut_of_the_same_source(self):
        cuts = self.declaration.source_cuts
        known = cuts[-1].cuts[0]
        for unknown in (CutDescription('fixture-cut', Gap('reference unavailable')),
                        CutDescription(Gap('encoding unavailable'), known.reference)):
            with self.subTest(unknown=unknown):
                mixed = replace(cuts[-1], cuts=(known, unknown))
                changed = replace(self.declaration, source_cuts=cuts[:-1] + (mixed,))
                self.check(changed, 'digest')
                self.check(seal(changed), 'cut-gap')
                self.check(self.declaration, 'selection', observed=seal(changed))

    def test_known_source_cannot_drop_its_original_owner_or_version(self):
        deployment = self.declaration.source_cuts[3].source
        for change in ({'owner': 'Fixture replacement'}, {'revision': None}):
            wrong = replace(deployment, **change)
            self.check(self.change_claim('configuration', ReferenceClaim((wrong,))), 'claims')

    def test_conflicting_source_digests_for_same_identity_cannot_share_one_cut(self):
        policy = self.declaration.source_cuts[5].source
        changed = replace(policy, digest='sha256:' + 'f' * 64)
        self.check(self.change_claim('isolation_policy', ReferenceClaim((changed,))), 'claims')

    def test_same_cut_identity_cannot_have_conflicting_digests_across_sources(self):
        cuts = self.declaration.source_cuts
        shared = cuts[0].cuts
        conflicting = replace(shared[0], reference=replace(shared[0].reference, digest='sha256:' + 'e' * 64))
        changed = replace(cuts[-1], cuts=(conflicting,))
        self.check(seal(replace(self.declaration, source_cuts=cuts[:-1] + (changed,))), 'source-closure')
        self.check(seal(replace(self.declaration, source_cuts=cuts[:-1] + (replace(changed, cuts=shared),))),
                   'fixture-only')

    def test_selection_checks_exact_scope_purpose_version_and_content(self):
        for changes in ({'tenant': 'other-tenant'}, {'principal': 'other-principal'},
                        {'lineage': ('other-lineage',)}, {'purpose': 'other-purpose'},
                        {'reference': replace(self.declaration.reference, revision='2')}):
            changed = replace(self.declaration, **changes)
            self.check(changed, 'digest')
            self.check(self.declaration, 'selection', observed=seal(changed))
        wrong_owner = replace(self.declaration.reference, owner='Fixture replacement')
        self.check(seal(replace(self.declaration, reference=wrong_owner)), 'identity')

    def test_validity_is_half_open_and_tick_is_exact(self):
        self.check(self.declaration, 'fixture-only', now=2)
        self.check(self.declaration, 'fixture-only', now=11)
        for now in (1, 12):
            self.check(self.declaration, 'validity', now=now)
        for now in (True, -1, 2**63):
            self.check(self.declaration, 'tick', now=now)
