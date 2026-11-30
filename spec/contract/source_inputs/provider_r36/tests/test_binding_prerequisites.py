from dataclasses import asdict, replace
import json
import unittest

import binding_prerequisites as b
import provider
from test_provider import fact


MANIFEST_DIGEST = 'sha256:' + 'a' * 64
OBSERVED_CUT = 'sha256:' + 'b' * 64
OTHER_CUT = 'sha256:' + 'c' * 64


def ref(kind, name, owner=b.AUTHORITY):
    return b.Ref(kind, 'namespace', owner, name, 'one', MANIFEST_DIGEST)


def exact_text(value):
    return json.dumps(asdict(value), ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def checked_basis(basis):
    payload = asdict(basis)
    payload['ref'].pop('digest')
    return replace(basis, ref=replace(basis.ref, digest=provider.digest(provider.canonical(payload))))


def selection(*, basis=None):
    if basis is None:
        basis = b.ConfigurationBasis(
            ref(b.CONFIGURATION, 'basis'), 'definition-bound-basis',
            ref(b.DEFINITION, 'definition'), ref(b.PROJECTION, 'projection'),
            (ref(b.PROFILE, 'profile-one', 'Capability Governance Authority'),
             ref(b.PROFILE, 'profile-two', 'Capability Governance Authority')),
            ref(b.SCOPE, 'scope', 'Capability Governance Authority'),
            (MANIFEST_DIGEST,),
        )
    basis = checked_basis(basis)
    payload = dict(
        definition_ref=exact_text(basis.definition), external_service_ref=exact_text(basis.projection),
        port_profiles=[exact_text(profile) for profile in basis.profiles], scope_ref=exact_text(basis.scope),
        configuration_refs=[exact_text(basis.ref)],
    )
    binding = fact(kind='ProviderBindingRef', payload=payload)
    refs = (basis.definition, basis.projection, *basis.profiles, basis.scope, basis.ref)
    context = provider.digest(provider.canonical({
        'lineage': binding['lineage'], 'scope': binding['scope'], 'scope_ref': asdict(basis.scope),
    }))
    observations = tuple(b.Observation(reference, OBSERVED_CUT, context, 'current', 'applicable')
                         for reference in refs)
    return b.Inputs(provider.encode(binding), observations, basis), provider.canonical(provider.key(binding))


class BindingPrerequisites(unittest.TestCase):
    def setUp(self):
        self.selected, self.key = selection()

    def compare(self, actual=None, *, expected=None, expected_key=None):
        return b.compare(self.selected if expected is None else expected,
                         self.selected if actual is None else actual,
                         expected_key=self.key if expected_key is None else expected_key)

    def test_exact_five_groups_supply_only_a_checkpoint(self):
        actual, key = selection()
        result = self.compare(actual, expected_key=key)
        self.assertEqual(result.state, 'revalidated')
        self.assertRegex(result.checkpoint, r'^sha256:[a-f0-9]{64}$')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.usable or result.binding_issued)

    def test_all_groups_required_before_any_comparison_succeeds(self):
        observations = self.selected.observations
        for index, observation in enumerate(observations):
            with self.subTest(ref=observation.ref):
                absent = replace(self.selected, observations=observations[:index] + observations[index + 1:])
                self.assertEqual(self.compare(absent).reason, 'prerequisite-coverage')

    def test_each_reference_rejects_different_revision_and_digest(self):
        observations = self.selected.observations
        for index, observation in enumerate(observations):
            for ref in (replace(observation.ref, revision='other'),
                        replace(observation.ref, digest=OTHER_CUT)):
                with self.subTest(ref=ref):
                    rows = observations[:index] + (replace(observation, ref=ref),) + observations[index + 1:]
                    self.assertEqual(self.compare(replace(self.selected, observations=rows)).reason,
                                     'prerequisite-reference-or-cut')

    def test_appropriate_current_observations_must_match_independent_selection(self):
        rows = self.selected.observations
        changed = replace(self.selected, observations=(replace(rows[0], cut_digest=OTHER_CUT), *rows[1:]))
        self.assertEqual(self.compare(changed, expected=changed).state, 'revalidated')
        self.assertEqual(self.compare(changed).reason, 'binding-prerequisite-drift')
        for status, applicability in (('revoked', 'applicable'), ('current', 'unknown'), ('unknown', 'applicable')):
            with self.subTest(status=status, applicability=applicability):
                bad = replace(rows[-1], status=status, applicability=applicability)
                actual = replace(self.selected, observations=(*rows[:-1], bad))
                self.assertEqual(self.compare(actual).reason, 'prerequisite-not-current-applicable')

    def test_profiles_are_ordered_and_conflicting_current_revisions_rejected(self):
        rows = self.selected.observations
        swapped = replace(self.selected, observations=(*rows[:2], rows[3], rows[2], *rows[4:]))
        self.assertEqual(self.compare(swapped).reason, 'prerequisite-reference-or-cut')
        basis = self.selected.basis
        duplicate, _ = selection(basis=replace(
            basis, profiles=(basis.profiles[0], replace(basis.profiles[0], revision='two')),
        ))
        self.assertEqual(self.compare(duplicate, expected=duplicate).reason, 'duplicate-reference')

    def test_basis_has_fixed_role_and_exact_content_digest(self):
        basis = self.selected.basis
        changed = replace(self.selected, basis=replace(basis, setting_digests=(OTHER_CUT,)))
        self.assertEqual(self.compare(changed).reason, 'basis-content-digest')
        runtime, _ = selection(basis=replace(basis, role='binding-bound-runtime'))
        self.assertEqual(self.compare(runtime, expected=runtime).reason, 'definition-bound-basis-required')

    def test_binding_or_later_configuration_cannot_substitute_a_prerequisite(self):
        basis = self.selected.basis
        wrong, _ = selection(basis=replace(basis, definition=ref('ProviderBindingRef', 'candidate-binding')))
        self.assertEqual(self.compare(wrong, expected=wrong).reason, 'typed-basis-reference')
        binding = json.loads(self.selected.binding)
        binding['payload']['configuration_refs'] = [exact_text(ref(b.CONFIGURATION, 'runtime-one'))]
        binding['payload_digest'] = provider.digest(provider.canonical(binding['payload']))
        wrong = replace(self.selected, binding=provider.encode(binding))
        self.assertEqual(self.compare(wrong, expected=wrong).reason, 'binding-basis-reference-mismatch')

    def test_key_must_identify_the_exact_binding(self):
        self.assertEqual(self.compare(expected_key=b'foreign').reason, 'binding-content-or-key')

    def test_prerequisite_applicability_cannot_be_reused_across_lineage_or_scope(self):
        for field, key, value in (
            ('lineage', 'tenant', {'space': 'tenant', 'namespace_owner': 'Lineage Authority',
                                  'local_identity': 'other'}),
            ('scope', 'purpose', 'other-purpose'),
        ):
            with self.subTest(field=field):
                fact = json.loads(self.selected.binding)
                fact[field][key] = value
                changed = replace(self.selected, binding=provider.encode(fact))
                self.assertEqual(self.compare(changed, expected=changed).reason,
                                 'prerequisite-context-mismatch')
