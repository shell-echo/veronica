"""Spec-derived finite content tests; no real Scenario or trusted-clock runs."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import selection as s
import window as w

ABC = 'sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
HELLO = 'sha256:2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824'
ROLE = 'BP05 Witness Scenario Authority'
IDENTITY = s.Identity('urn:test:scenario', ROLE, 'design')
KEY = s.AuthorityKey(ROLE, IDENTITY)
REF = s.Ref('WitnessScenarioRevision', ROLE, IDENTITY, 'exact-z', ABC)
CONTENT = s.Content(REF, b'abc')
CLAIM = s.Claim(KEY, REF)
SCOPE = w.Scope(REF, 'independently-selected-profile', HELLO, 'synthetic-domain-A')
WINDOW = w.Window(SCOPE, 10, 20)
DESIGN = w.Design(SCOPE, True, WINDOW)
USE = w.Use(SCOPE, 'consumer-A', 'planned-occurrence-1', 'assessment', 'selected-sample-1')
TIME = w.TimeClaim(USE, 15)


class WindowTests(unittest.TestCase):
    def assess(self, actual=CONTENT, **kw):
        args = dict(expected=CONTENT, expected_key=KEY, actual_key=KEY, known_claims=(CLAIM,),
                    expected_design=DESIGN, actual_design=DESIGN,
                    expected_use=USE, actual_use=USE, time_claim=TIME)
        args.update(kw)
        return w.assess(actual, **args)

    def rejects(self, code, **kw):
        with self.assertRaisesRegex(s.Rejection, '^' + code + '$'):
            self.assess(**kw)

    def phase(self, phase, tick=15):
        use = replace(USE, phase=phase)
        return self.assess(expected_use=use, actual_use=use, time_claim=w.TimeClaim(use, tick))

    def test_four_new_use_phases_compare_independently(self):
        for phase in ('assessment', 'execution', 'repetition', 'proof-consumption'):
            result = self.phase(phase)
            self.assertEqual(result.window_relation, 'inside-declared-window')
            self.assertIs(result.new_use_window_block, False)
            self.assertFalse(result.use_authorized)

    def test_before_and_after_stop_new_positive_use(self):
        for phase in ('assessment', 'execution', 'repetition', 'proof-consumption'):
            for tick, expected in ((9, 'before-declared-window'), (21, 'after-declared-window')):
                result = self.phase(phase, tick)
                self.assertEqual(result.window_relation, expected)
                self.assertIs(result.new_use_window_block, True)
                self.assertFalse(result.kernel_obligations_waived)

    def test_endpoints_are_unknown_not_invented_interval_rules(self):
        for tick in (10, 20):
            result = self.assess(time_claim=replace(TIME, tick=tick))
            self.assertEqual(result.window_relation, 'endpoint-unresolved')
            self.assertTrue(result.new_use_window_block)

    def test_zero_width_window_has_no_assumed_eligible_endpoint(self):
        design = replace(DESIGN, window=replace(WINDOW, lower=20))
        for tick, relation in ((19, 'before-declared-window'), (20, 'endpoint-unresolved'),
                               (21, 'after-declared-window')):
            result = self.assess(expected_design=design, actual_design=design,
                                 time_claim=replace(TIME, tick=tick))
            self.assertEqual(result.window_relation, relation)
            self.assertTrue(result.new_use_window_block)

    def test_required_missing_window_stays_unknown(self):
        design = replace(DESIGN, window=None)
        result = self.assess(expected_design=design, actual_design=design, time_claim=None)
        self.assertEqual(result.window_relation, 'missing-required-window')
        self.assertTrue(result.new_use_window_block)
        self.assertTrue(result.unresolved)

    def test_declared_window_requires_time_even_if_profile_optional(self):
        for required in (True, False):
            design = replace(DESIGN, window_required=required)
            result = self.assess(expected_design=design, actual_design=design, time_claim=None)
            self.assertEqual(result.window_relation, 'missing-time')
            self.assertTrue(result.new_use_window_block)

    def test_optional_absent_window_does_not_invent_time_precondition(self):
        design = replace(DESIGN, window_required=False, window=None)
        result = self.assess(expected_design=design, actual_design=design, time_claim=None)
        self.assertEqual(result.window_relation, 'no-declared-window')
        self.assertIs(result.new_use_window_block, False)
        self.assertFalse(result.use_authorized)

    def test_optional_declared_expiry_still_blocks_new_use(self):
        design = replace(DESIGN, window_required=False)
        result = self.assess(expected_design=design, actual_design=design,
                             time_claim=replace(TIME, tick=21))
        self.assertEqual(result.window_relation, 'after-declared-window')
        self.assertTrue(result.new_use_window_block)

    def test_historical_comparison_does_not_become_semantic_use(self):
        for tick in (9, 15, 21):
            result = self.phase('historical-comparison', tick)
            self.assertIsNone(result.new_use_window_block)
            self.assertTrue(result.original_domain_controls_required)
            self.assertFalse(result.read_authorized)
            self.assertFalse(result.historical_outcomes_rewritten)

    def test_inflight_stop_cleanup_recovery_remain_original_domain(self):
        for phase in ('in-flight-observation', 'stop', 'cleanup', 'recovery'):
            result = self.phase(phase, 21)
            self.assertIsNone(result.new_use_window_block)
            for flag in ('automatic_cancellation', 'automatic_restoration',
                         'historical_outcomes_rewritten', 'other_owner_limits_overridden'):
                self.assertIs(getattr(result, flag), False)
            self.assertTrue(result.original_domain_controls_required)

    def test_phase_change_cannot_reuse_assessment_time(self):
        for phase in ('execution', 'repetition', 'proof-consumption', 'historical-comparison'):
            use = replace(USE, phase=phase)
            self.rejects('time-use-binding', expected_use=use, actual_use=use)

    def test_each_occurrence_consumer_sample_is_exact(self):
        for field in ('consumer', 'occurrence', 'time_sample'):
            use = replace(USE, **{field: 'different'})
            self.rejects('independent-use', actual_use=use)
            self.rejects('time-use-binding', expected_use=use, actual_use=use)
            result = self.assess(expected_use=use, actual_use=use, time_claim=w.TimeClaim(use, 15))
            self.assertEqual(result.use, use)
            self.assertFalse(result.use_authorized)

    def test_same_binding_replay_never_establishes_freshness(self):
        self.assertEqual(self.assess(), self.assess())
        self.assertIn('governed_time_authenticity_freshness_and_independent_acquisition',
                      self.assess().unproven)
        self.assertTrue(self.assess().unresolved)

    def test_each_profile_and_time_domain_dimension_is_independently_bound(self):
        for field, value in (('profile', 'another-profile'), ('profile_digest', ABC),
                             ('time_domain', 'synthetic-domain-B')):
            scope = replace(SCOPE, **{field: value})
            design = w.Design(scope, True, w.Window(scope, 10, 20))
            self.rejects('independent-design', actual_design=design)
            self.rejects('use-design-scope', actual_use=replace(USE, scope=scope))
            self.rejects('time-use-binding', time_claim=replace(TIME, use=replace(USE, scope=scope)))

    def test_exact_scenario_version_cannot_be_replaced(self):
        scope = replace(SCOPE, scenario=replace(REF, revision='newer'))
        design = w.Design(scope, True, w.Window(scope, 10, 20))
        self.rejects('design-exact-scenario', actual_design=design)
        self.rejects('design-exact-scenario', expected_design=design)

    def test_declared_window_cannot_extend_in_place(self):
        for window in (replace(WINDOW, lower=0), replace(WINDOW, upper=30), None):
            self.rejects('independent-design', actual_design=replace(DESIGN, window=window))
        self.rejects('independent-design', actual_design=replace(DESIGN, window_required=False))

    def test_known_window_scope_conflict_is_not_hidden_by_missing_time(self):
        window = replace(WINDOW, scope=replace(SCOPE, profile='wrong'))
        self.rejects('window-design-scope', actual_design=replace(DESIGN, window=window), time_claim=None)

    def test_known_time_conflict_not_hidden_by_missing_window(self):
        for required in (True, False):
            design = replace(DESIGN, window=None, window_required=required)
            bad = replace(TIME, use=replace(USE, occurrence='stale'))
            self.rejects('time-use-binding', expected_design=design, actual_design=design, time_claim=bad)

    def test_content_selection_is_executed_not_only_a_ref_check(self):
        self.rejects('whole-content-digest', actual=replace(CONTENT, raw=b'abcd'))
        self.rejects('independent-exact-ref', actual=s.Content(replace(REF, digest=HELLO), b'hello'))
        self.rejects('independent-logical-key', actual_key=replace(KEY, identity=replace(IDENTITY, space='x')))
        self.rejects('conflicting-selected-version-claim', known_claims=(s.Claim(KEY, replace(REF, digest=HELLO)),))

    def test_missing_claim_unknown_retained_and_conflict_not_hidden(self):
        result = self.assess(known_claims=(), time_claim=None)
        self.assertFalse(result.selection.selected_claim_present)
        self.assertTrue(result.selection.unresolved)
        self.assertTrue(result.unresolved)
        a = replace(REF, revision='other')
        self.rejects('conflicting-known-version-claim', time_claim=None,
                     known_claims=(s.Claim(KEY, a), s.Claim(KEY, replace(a, digest=HELLO))))

    def test_matching_opaque_bytes_do_not_establish_native_window_or_profile(self):
        result = self.assess()
        self.assertTrue(result.selection.content_matches)  # abc is not native Scenario.
        self.assertIn('window_extraction_from_complete_native_scenario', result.unproven)
        self.assertIn('independent_selected_profile_authority_and_requirements', result.unproven)
        for flag in ('source_authenticated', 'source_current', 'read_authorized', 'use_authorized',
                     'witness_execution', 'witness_passed', 'gate_passed'):
            self.assertIs(getattr(result, flag), False)

    def test_frozen_inputs_outputs_and_fixed_flags(self):
        for obj, field, value in ((SCOPE, 'profile', 'x'), (WINDOW, 'upper', 30),
                                  (DESIGN, 'window_required', False), (USE, 'phase', 'execution'),
                                  (TIME, 'tick', 19), (self.assess(), 'use_authorized', True)):
            with self.assertRaises(FrozenInstanceError):
                setattr(obj, field, value)
        with self.assertRaises(TypeError):
            w.Relation(self.assess().selection, USE, 'inside-declared-window', False, use_authorized=True)

    def test_tick_type_domain_and_inclusive_private_bounds(self):
        for tick in (True, 15.0, '15', None, -(2 ** 63) - 1, 2 ** 63):
            self.rejects('tick-domain', time_claim=replace(TIME, tick=tick))
        for tick in (-(2 ** 63), 2 ** 63 - 1):
            self.assertTrue(self.assess(time_claim=replace(TIME, tick=tick)).new_use_window_block)
        for name in ('lower', 'upper'):
            for tick in (False, 10.0, 2 ** 63):
                self.rejects('tick-domain', actual_design=replace(DESIGN, window=replace(WINDOW, **{name: tick})))

    def test_reversed_window_rejects_before_missing_time(self):
        design = replace(DESIGN, window=replace(WINDOW, lower=21))
        self.rejects('window-order', actual_design=design, time_claim=None)

    def test_strict_nested_types_no_boolean_trust_shortcut(self):
        for bad in (True, {}, WINDOW):
            self.rejects('design-type', actual_design=bad)
        self.rejects('window-requirement-type', actual_design=replace(DESIGN, window_required=1))
        self.rejects('window-type', actual_design=replace(DESIGN, window=True))
        self.rejects('scope-type', actual_design=replace(DESIGN, scope=True))
        self.rejects('use-type', actual_use=True)
        self.rejects('time-claim-type', time_claim=True)
        self.rejects('use-type', time_claim=replace(TIME, use=True))
        with self.assertRaises(TypeError):
            w.assess(CONTENT, trusted_time=True)

    def test_texts_and_profile_digest_are_exact(self):
        for field in ('profile', 'time_domain'):
            for text, code in (('', 'text-domain'), ('x' * 201, 'text-domain'),
                               ('e\u0301', 'exact-text'), ('x\n', 'exact-text')):
                scope = replace(SCOPE, **{field: text})
                self.rejects(code, actual_design=w.Design(scope, True, w.Window(scope, 10, 20)))
        for field in ('consumer', 'occurrence', 'time_sample'):
            self.rejects('exact-text', actual_use=replace(USE, **{field: 'x\n'}))
        for digest in (HELLO.upper(), HELLO + '\n', HELLO[7:], False):
            self.rejects('profile-digest-format', actual_design=replace(DESIGN, scope=replace(SCOPE, profile_digest=digest)))

    def test_unknown_phase_or_subclass_rejects(self):
        for phase in ('latest', 'read', 'execution ', True, None):
            self.rejects('use-phase', actual_use=replace(USE, phase=phase))
        class ExtraTime(w.TimeClaim):
            pass
        self.rejects('time-claim-type', time_claim=ExtraTime(USE, 15))

    def test_all_phase_outputs_keep_kernel_and_other_owner_limits(self):
        for phase in ('assessment', 'execution', 'repetition', 'proof-consumption',
                      'historical-comparison', 'in-flight-observation', 'stop', 'cleanup', 'recovery'):
            for tick in (9, 10, 15, 20, 21):
                result = self.phase(phase, tick)
                self.assertTrue(result.unresolved)
                self.assertFalse(result.use_authorized)
                self.assertFalse(result.kernel_obligations_waived)
                self.assertFalse(result.other_owner_limits_overridden)
                self.assertFalse(result.automatic_restoration)
                self.assertFalse(result.automatic_cancellation)


if __name__ == '__main__':
    unittest.main(verbosity=2)
