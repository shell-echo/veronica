from dataclasses import replace
import unittest

import allocation as a
import consumer
import consumption as c
from reservation_store import ReservationRejected
from test_allocation import ref
import test_successor as fixtures


class ConsumerTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.SuccessorTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.store = self.fixture.store
        self.authorization = self.fixture.fixture.issuance['expected_decision'].authorization

    def inputs(self, authorization=None, *, required_current_subjects=(), handling_purpose=None,
               handling_policy=None):
        content = authorization or self.authorization
        use = consumer.Use(content.oad.oad, content.oad.boundary, content.actor, content.payload_digest,
                           required_current_subjects=required_current_subjects, handling_purpose=handling_purpose,
                           handling_policy=handling_policy)
        current = tuple(replace(item, observation=replace(item.observation, revision='at-use'))
                        for item in content.current_inputs)
        observation = consumer.Observation(
            use, current, ref(c.SOURCE_ORDER, a.AUTHORIZATION, 'at-use-order'), 'established',
        )
        return dict(use=use, expected_observation=observation, observed=observation)

    @staticmethod
    def original_handling():
        handling = ref('DataHandlingDecision', 'Data Handling Authority', 'required-handling')
        return c.CurrentInput(handling, ref(c.CURRENT_INPUT, handling.issuer, 'handling-at-issue'), 'current')

    def issue_with_handling(self):
        source = self.original_handling()
        issuance_fixture = self.fixture.fixture.fixture
        issuance = issuance_fixture.inputs(number=3, oad_name='with-handling')
        decision = issuance['expected_decision']
        authorization = replace(decision.authorization, current_inputs=(*decision.authorization.current_inputs, source))
        decision = issuance_fixture.seal(replace(decision, authorization=authorization))
        self.store.record_standalone(**(issuance | {'expected_decision': decision, 'observed_decision': decision}))

        return decision.authorization, self.handling_inputs(decision.authorization, source.subject)

    def handling_inputs(self, authorization, handling):
        args = self.inputs(authorization, required_current_subjects=(handling,),
                           handling_purpose='approved-purpose', handling_policy=authorization.policy)
        observation = args['observed']
        current = {item.subject: item for item in observation.current}
        proof = consumer.HandlingObservation(
            current[handling], observation.use.boundary, observation.use.actor,
            observation.use.payload_digest, 'approved-purpose', 'allowed',
        )
        applicability = consumer.HandlingApplicability(args['use'], current[authorization.policy], 'required', handling)
        observation = replace(observation, handling=proof, handling_applicability=applicability)
        return dict(use=args['use'], expected_observation=observation, observed=observation)

    def test_exact_positive_use_compares_the_new_observation_without_writing(self):
        before = self.fixture.snapshot()
        result = self.store.check_oad_use(**self.inputs())
        self.assertEqual((result.state, result.reason), ('revalidated', 'oad-local-use-check-only'))
        self.assertEqual(result.cut_digest, self.fixture.new_issue.checkpoint.digest)
        self.assertFalse(result.usable or result.effect_permitted)
        self.assertEqual(self.fixture.snapshot(), before)

    def test_finite_oad_uses_the_same_check_without_consuming_again(self):
        finite = self.fixture.fixture.fixture.fixture.inputs(request_number=3, oad_name='finite')
        self.store.consume(**finite)
        before = self.fixture.snapshot()
        result = self.store.check_oad_use(**self.inputs(finite['expected_authorization']))
        self.assertEqual(result.state, 'revalidated')
        self.assertFalse(result.usable or result.effect_permitted)
        self.assertEqual(self.fixture.snapshot(), before)

    def test_earlier_comparison_cannot_survive_restriction_or_supersession(self):
        args = self.inputs()
        self.assertEqual(self.store.check_oad_use(**args).state, 'revalidated')
        self.store.supersede_oad(**self.fixture.inputs())
        self.assertEqual(self.store.check_oad_use(**args).reason, 'oad-superseded')
        selected = self.fixture.fixture.inputs()
        view = self.store.read_oad_disposition(args['use'].oad)
        request = replace(selected['request'], expected_watermark=view.watermark)
        self.store.restrict_oad(**(selected | {'request': request, 'expected_request': request}))
        self.assertEqual(self.store.check_oad_use(**args).reason, 'oad-restricted')

    def test_wrong_revision_actor_lineage_and_payload_fail_with_matching_observations(self):
        args = self.inputs()
        use = args['use']
        for invalid in (
            replace(use, oad=replace(use.oad, revision='wrong')),
            replace(use, actor=replace(use.actor, local_identity='wrong')),
            replace(use, boundary=replace(use.boundary, tenant=replace(use.boundary.tenant, local_identity='wrong'))),
            replace(use, payload_digest='sha256:' + 'f' * 64),
        ):
            observation = replace(args['observed'], use=invalid)
            with self.subTest(invalid=invalid):
                result = self.store.check_oad_use(invalid, expected_observation=observation, observed=observation)
                self.assertEqual((result.state, result.reason), ('blocked', 'oad-use-mismatch'))

    def test_missing_stale_and_unknown_source_inputs_fail_closed(self):
        args = self.inputs()
        observation = args['observed']
        for invalid, reason in (
            (replace(observation, current=observation.current[:-1]), 'oad-current-input-selection'),
            (replace(observation, current=tuple(reversed(observation.current))), 'oad-current-input-selection'),
            (replace(observation, current=(replace(observation.current[0], disposition='revoked'),)
                     + observation.current[1:]), 'use-observation'),
            (replace(observation, ordering='unknown'), 'use-observation'),
        ):
            with self.subTest(invalid=invalid):
                result = self.store.check_oad_use(args['use'], expected_observation=invalid, observed=invalid)
                self.assertEqual((result.state, result.reason), ('unresolved', reason))
        valid_drift = replace(observation, source_order=replace(observation.source_order, revision='different'))
        self.assertTrue(consumer.valid_observation(valid_drift, args['use']))
        self.assertEqual(self.store.check_oad_use(**(args | {'observed': valid_drift})).reason, 'use-observation')

    def test_incomplete_oad_and_matching_observation_lack_an_independently_required_input(self):
        handling = ref('DataHandlingDecision', 'Data Handling Authority', 'required-handling')
        before = self.fixture.snapshot()
        args = self.inputs(required_current_subjects=(handling,))
        result = self.store.check_oad_use(**args)
        self.assertEqual((result.state, result.reason), ('unresolved', 'oad-required-current-input'))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_required_handling_must_match_its_committed_ref_and_current_observation(self):
        authorization, args = self.issue_with_handling()
        handling = args['use'].required_current_subjects[0]
        before = self.fixture.snapshot()

        self.assertEqual(self.store.check_oad_use(**args).state, 'revalidated')
        for wrong in (replace(handling, revision='other'), replace(handling, digest='sha256:' + 'f' * 64)):
            with self.subTest(wrong=wrong):
                changed = self.inputs(authorization, required_current_subjects=(wrong,))
                self.assertEqual(self.store.check_oad_use(**changed).reason, 'oad-required-current-input')
        current = args['observed'].current
        for altered, reason in ((current[:-1], 'oad-current-input-selection'),
                                (current[:-1] + (replace(current[-1], disposition='unknown'),), 'use-observation')):
            with self.subTest(reason=reason):
                observed = replace(args['observed'], current=altered, handling=None)
                result = self.store.check_oad_use(args['use'], expected_observation=observed, observed=observed)
                self.assertEqual((result.state, result.reason), ('unresolved', reason))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_committed_handling_needs_independent_selection_and_current_outcome(self):
        authorization, args = self.issue_with_handling()
        before = self.fixture.snapshot()
        self.assertEqual(self.store.check_oad_use(**self.inputs(authorization)).reason, 'oad-handling-selection')

        original = args['observed']
        for handling, state, reason in (
            (None, 'unresolved', 'oad-handling-observation'),
            (replace(original.handling, outcome='denied'), 'blocked', 'oad-handling-denied'),
            (replace(original.handling, outcome='unresolved'), 'unresolved', 'oad-handling-unresolved'),
        ):
            with self.subTest(handling=handling):
                observation = replace(original, handling=handling)
                result = self.store.check_oad_use(args['use'], expected_observation=observation, observed=observation)
                self.assertEqual((result.state, result.reason), (state, reason))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_handling_observation_must_cover_exact_use_and_current_input(self):
        _, args = self.issue_with_handling()
        original = args['observed']
        proof = original.handling
        for field, wrong in (
            ('boundary', replace(proof.boundary, operation=replace(proof.boundary.operation, revision='other'))),
            ('actor', replace(proof.actor, local_identity='other')),
            ('payload_digest', 'sha256:' + 'a' * 64),
            ('purpose', 'different-purpose'),
            ('current', replace(proof.current, observation=replace(proof.current.observation, revision='other'))),
        ):
            with self.subTest(field=field):
                observed = replace(original, handling=replace(proof, **{field: wrong}))
                result = self.store.check_oad_use(args['use'], expected_observation=observed, observed=observed)
                self.assertEqual((result.state, result.reason), ('unresolved', 'use-observation'))

        drift = replace(original, handling=replace(proof, outcome='denied'))
        self.assertTrue(consumer.valid_observation(drift, args['use']))
        self.assertEqual(self.store.check_oad_use(**(args | {'observed': drift})).reason, 'use-observation')

    def test_selected_policy_must_match_the_oad_policy_even_with_matching_observations(self):
        _, args = self.issue_with_handling()
        before = self.fixture.snapshot()
        original = args['observed']
        lookup = original.handling_applicability
        for replacement in (replace(lookup.policy.subject, revision='other-policy'),
                            replace(lookup.policy.subject, digest='sha256:' + 'f' * 64)):
            with self.subTest(replacement=replacement):
                selected = replace(args['use'], handling_policy=replacement)
                policy = replace(lookup.policy, subject=replacement)
                current = tuple(policy if item == lookup.policy else item for item in original.current)
                observed = replace(original, use=selected, current=current,
                                   handling_applicability=replace(lookup, use=selected, policy=policy))
                self.assertTrue(consumer.valid_observation(observed, selected))
                result = self.store.check_oad_use(selected, expected_observation=observed, observed=observed)
                self.assertEqual((result.state, result.reason), ('unresolved', 'oad-handling-policy-mismatch'))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_unknown_and_negative_oads_never_revalidate(self):
        args = self.inputs()
        missing = replace(args['use'], oad=ref(a.OAD, a.AUTHORIZATION, 'unknown'))
        comparison = replace(args['observed'], use=missing)
        result = self.store.check_oad_use(missing, expected_observation=comparison, observed=comparison)
        self.assertEqual((result.state, result.reason), ('unresolved', 'unknown-oad'))
        for number, outcome in enumerate(('denied', 'unresolved'), 3):
            issuance = self.fixture.fixture.fixture.nonpositive_inputs(outcome, number=number, oad_name=outcome)
            self.store.record_standalone(**issuance)
            use = replace(args['use'], oad=issuance['expected_decision'].disposition.oad.oad)
            comparison = replace(args['observed'], use=use)
            result = self.store.check_oad_use(use, expected_observation=comparison, observed=comparison)
            self.assertEqual((result.state, result.reason), ('blocked', 'oad-outcome-not-authorized'))

    def test_damaged_unrelated_obligation_blocks_read_snapshot(self):
        self.fixture.db.execute('DELETE FROM main.approval_publication WHERE event=?',
                                (self.fixture.new_issue.publication,))
        with self.assertRaisesRegex(ReservationRejected, 'history-approval_publication'):
            self.store.check_oad_use(**self.inputs())
        self.assertFalse(self.fixture.db.in_transaction)


if __name__ == '__main__':
    unittest.main()
