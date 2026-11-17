"""Independent fixed content vectors for the finite r36 relation, not S1-S20 runs."""
from dataclasses import FrozenInstanceError, replace
import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import selection as s

# Published SHA-256 known-answer vector, independently fixed before actual input.
ABC = 'sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
HELLO = 'sha256:2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824'
ROLE = 'BP05 Witness Scenario Authority'
ID = s.Identity('urn:test:scenario', ROLE, 'fixed-design')
KEY = s.AuthorityKey(ROLE, ID)
REF = s.Ref('WitnessScenarioRevision', ROLE, ID, 'revision-z', ABC)
SELECTED = s.Content(REF, b'abc')
CLAIM = s.Claim(KEY, REF)


class SelectionTests(unittest.TestCase):
    def compare(self, actual=SELECTED, **kw):
        args = dict(expected=SELECTED, expected_key=KEY, actual_key=KEY, known_claims=(CLAIM,))
        args.update(kw)
        return s.compare(actual, **args)

    def rejects(self, code, actual=SELECTED, **kw):
        with self.assertRaisesRegex(s.Rejection, '^' + code + '$'):
            self.compare(actual, **kw)

    def test_fixed_known_answer_exact_whole_content(self):
        result = self.compare(s.Content(replace(REF), bytes(bytearray(b'abc'))))
        self.assertTrue(result.content_matches)
        self.assertTrue(result.selected_claim_present)
        self.assertEqual(result.ref, REF)

    def test_all_permission_flags_remain_false(self):
        for claims in ((), (CLAIM,)):
            result = self.compare(known_claims=claims)
            self.assertTrue(result.unresolved)
            self.assertEqual(result.unproven, s.UNPROVEN)
            self.assertEqual(len(result.unproven), 8)
            for flag in ('source_authenticated', 'source_current', 'read_authorized', 'use_authorized',
                         'witness_execution', 'witness_passed', 'gate_passed'):
                self.assertIs(getattr(result, flag), False)

    def test_replay_does_not_refresh_knowledge(self):
        self.assertEqual(self.compare(), self.compare())
        self.assertEqual(self.compare(known_claims=()), self.compare(known_claims=()))

    def test_frozen_values_and_result(self):
        for obj, name, value in ((ID, 'local_identity', 'other'), (KEY, 'authority', 'other'),
                                 (REF, 'revision', 'other'), (SELECTED, 'raw', b'hello'),
                                 (CLAIM, 'ref', None), (self.compare(), 'use_authorized', True)):
            with self.subTest(name=name), self.assertRaises(FrozenInstanceError):
                setattr(obj, name, value)
        with self.assertRaises(TypeError):
            s.Comparison(REF, True, use_authorized=True)

    def test_different_versions_coexist_no_ordering(self):
        # revision-a sorts before revision-z; insertion order has no meaning.
        other = replace(REF, revision='revision-a', digest=HELLO)
        both = (CLAIM, s.Claim(KEY, other))
        for claims in (both, tuple(reversed(both))):
            self.assertTrue(self.compare(known_claims=claims).selected_claim_present)
            result = self.compare(s.Content(other, b'hello'), expected=s.Content(other, b'hello'),
                                  known_claims=claims)
            self.assertEqual(result.ref, other)
            self.assertFalse(result.use_authorized)

    def test_exact_revision_substitution_rejects(self):
        for token in ('revision-zz', 'revision-999', 'latest', 'current', 'revision-z '):
            with self.subTest(token=token):
                self.rejects('independent-exact-ref', replace(SELECTED, ref=replace(REF, revision=token)))

    def test_local_family_or_other_identity_substitution(self):
        for field in ('space', 'local_identity'):
            changed = replace(ID, **{field: 'other'})
            self.rejects('logical-key-binding', replace(SELECTED, ref=replace(REF, identity=changed)))

    def test_wrong_type_issuer_or_namespace(self):
        self.rejects('scenario-type', replace(SELECTED, ref=replace(REF, type='WitnessExecution')))
        self.rejects('declared-issuer-role', replace(SELECTED, ref=replace(REF, issuer='self-signed-role')))
        bad_id = replace(ID, namespace_owner='author')
        self.rejects('declared-namespace-role', replace(SELECTED, ref=replace(REF, identity=bad_id)))

    def test_independent_key_substitution_rejects(self):
        for field in ('space', 'local_identity'):
            self.rejects('independent-logical-key', actual_key=replace(KEY, identity=replace(ID, **{field: 'x'})))
        self.rejects('declared-key-role', actual_key=replace(KEY, authority='other'))
        self.rejects('logical-key-type', actual_key=(KEY, REF.revision, REF.digest))

    def test_expected_key_must_bind_expected_ref(self):
        other = replace(KEY, identity=replace(ID, local_identity='other'))
        self.rejects('logical-key-binding', expected_key=other, actual_key=other)

    def test_whole_bytes_not_prefix_or_header_digest(self):
        for raw in (b'ab', b'abcd', b'abc\x00', b' abc', b'abc\n', b'hello'):
            with self.subTest(raw=raw):
                self.rejects('whole-content-digest', replace(SELECTED, raw=raw))

    def test_changed_content_with_correct_self_digest_not_expected(self):
        self.rejects('independent-exact-ref', s.Content(replace(REF, digest=HELLO), b'hello'))

    def test_expected_content_is_also_checked(self):
        self.rejects('whole-content-digest', expected=replace(SELECTED, raw=b'hello'))

    def test_expected_content_independence_not_inferred(self):
        # Caller can copy actual into expected. Even then no trust or use follows.
        result = self.compare(expected=SELECTED)
        self.assertTrue(result.unresolved)
        self.assertIn('independent_selection_and_lawful_acquisition', result.unproven)
        self.assertIn('complete_native_scenario_branch_coverage_closure', result.unproven)

    def test_selected_permanent_claim_conflict(self):
        self.rejects('conflicting-selected-version-claim',
                     known_claims=(s.Claim(KEY, replace(REF, digest=HELLO)),))

    def test_other_version_conflict_even_if_selected_claim_absent(self):
        a = replace(REF, revision='other')
        b = replace(a, digest=HELLO)
        self.rejects('conflicting-known-version-claim', known_claims=(s.Claim(KEY, a), s.Claim(KEY, b)))

    def test_other_logical_identity_not_false_version_conflict(self):
        other_id = replace(ID, local_identity='separate-design')
        other_key = replace(KEY, identity=other_id)
        other = s.Claim(other_key, replace(REF, identity=other_id, digest=HELLO))
        self.assertTrue(self.compare(known_claims=(CLAIM, other)).selected_claim_present)

    def test_claim_routing_cannot_split_writer(self):
        self.rejects('logical-key-type', known_claims=(s.Claim((KEY, REF.revision), REF),))
        wrong = replace(KEY, identity=replace(ID, space='different-space'))
        self.rejects('logical-key-binding', known_claims=(s.Claim(wrong, REF),))

    def test_duplicate_claim_not_second_registration(self):
        self.rejects('duplicate-known-version-claim', known_claims=(CLAIM, CLAIM))

    def test_empty_or_other_only_claims_stay_unknown(self):
        for claims in ((), (s.Claim(KEY, replace(REF, revision='other')),)):
            result = self.compare(known_claims=claims)
            self.assertFalse(result.selected_claim_present)
            self.assertTrue(result.unresolved)
            self.assertFalse(result.use_authorized)

    def test_known_conflict_not_hidden_by_other_unknown(self):
        other = s.Claim(KEY, replace(REF, revision='other'))
        conflict = s.Claim(KEY, replace(REF, digest=HELLO))
        for claims in ((other, conflict), (conflict, other)):
            self.rejects('conflicting-selected-version-claim', known_claims=claims)

    def test_claim_collection_and_element_types(self):
        for claims in ([], [CLAIM], None, {'claim': CLAIM}):
            self.rejects('claim-budget-or-type', known_claims=claims)
        self.rejects('claim-type', known_claims=(REF,))

    def test_claim_limit_inclusive_and_overflow(self):
        claims = tuple(s.Claim(KEY, replace(REF, revision='v' + str(n))) for n in range(128))
        self.assertFalse(self.compare(known_claims=claims).selected_claim_present)
        self.rejects('claim-budget-or-type', known_claims=claims + (CLAIM,))

    def test_content_size_inclusive_bounds(self):
        for size in (1, 2 * 1024 * 1024):
            raw = b'x' * size
            ref = replace(REF, digest='sha256:' + hashlib.sha256(raw).hexdigest())
            content = s.Content(ref, raw)
            self.assertTrue(self.compare(content, expected=content, known_claims=()).content_matches)
        for raw in (b'', b'x' * (2 * 1024 * 1024 + 1)):
            self.rejects('content-budget-or-type', replace(SELECTED, raw=raw))

    def test_bytes_only_no_mutable_or_decoding(self):
        for raw in ('abc', bytearray(b'abc'), memoryview(b'abc'), None):
            self.rejects('content-budget-or-type', replace(SELECTED, raw=raw))
        for actual in (None, {'ref': REF, 'raw': b'abc'}, (REF, b'abc')):
            self.rejects('content-type', actual)

    def test_digest_format_is_exact(self):
        for digest in (ABC.upper(), ABC + '\n', 'sha256:' + '0' * 63, HELLO[7:], 1, None):
            self.rejects('digest-format', replace(SELECTED, ref=replace(REF, digest=digest)))

    def test_text_nfc_controls_and_length(self):
        for revision, code in (('', 'text-domain'), ('x' * 201, 'text-domain'),
                               ('e\u0301', 'exact-text'), ('a\x00', 'exact-text'),
                               ('a\n', 'exact-text'), ('\ud800', 'exact-text'), (False, 'text-domain')):
            self.rejects(code, replace(SELECTED, ref=replace(REF, revision=revision)))
        for revision in ('x', 'x' * 200, '\u00e9'):
            ref = replace(REF, revision=revision)
            obj = s.Content(ref, b'abc')
            self.assertTrue(self.compare(obj, expected=obj, known_claims=()).content_matches)

    def test_all_identity_dimensions_validated_even_in_other_claims(self):
        for field in ('space', 'namespace_owner', 'local_identity'):
            ref = replace(REF, identity=replace(ID, **{field: ''}))
            self.rejects('text-domain', known_claims=(s.Claim(KEY, ref),))
        self.rejects('identity-type', replace(SELECTED, ref=replace(REF, identity={'local_identity': 'x'})))
        self.rejects('ref-type', replace(SELECTED, ref=None))

    def test_subclasses_are_not_native_adapter_inputs(self):
        class ExtendedKey(s.AuthorityKey):
            pass
        self.rejects('logical-key-type', actual_key=ExtendedKey(ROLE, ID))


if __name__ == '__main__':
    unittest.main(verbosity=2)
