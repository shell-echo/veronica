from dataclasses import replace
import unittest

from approval_use_r36.allocation import Identity

from . import handling_coverage as handling
from . import merge_admissions as merge
from . import merge_preconditions as model
from . import test_endpoint_order as endpoint_fixtures
from . import test_merge_admissions as fixtures


class MergePreconditionsTests(unittest.TestCase):
    def setUp(self):
        self.prepare()

    def prepare(self, *, cross_workspace=False):
        endpoint = endpoint_fixtures.EndpointOrderTests()
        endpoint.setUp()
        self.endpoint = endpoint
        request = endpoint.action.merge.request
        self.context = self.make_context(request, cross_workspace=cross_workspace)
        request = replace(request, contribution_cuts=tuple(item.cut for item in self.context.contributions))
        self.action = replace(endpoint.action, merge=replace(endpoint.action.merge, request=request))
        self.records = tuple(replace(item, request=request) for item in endpoint.merge.observed)
        self.sources = tuple(fixtures.source(owner or 'Workspace Policy Issuer', kind, role)
                             for role, owner, kind, _, _ in model.PREDICATES)
        self.positions = {role: index for index, (role, *_) in enumerate(model.PREDICATES)}
        self.prepare_handling(request)
        self.context_observation = model.ContextObservation(
            self.action, self.context, 'current', 'current', 'complete', 'current', 'allowed', 'current', 'compatible',
        )

    def prepare_handling(self, request, *, content_safety=True, handling_outcome='allowed', outcomes=None):
        classes = tuple(Identity('DataClassRef', 'Data Class Registry', identity)
                        for identity in ('restricted', 'retained'))
        coverage = tuple(handling.Coverage(cut, tuple(handling.ClassifiedSource(
            fixtures.source(handling.CLASSIFIER, 'DataClassificationDecision', f'data-{index}-{classifier}'), classes,
        ) for classifier in ('policy', 'provenance'))) for index, cut in enumerate(request.contribution_cuts))
        self.handling_selection = handling.HandlingRequest(
            request, 'merge-content', request.workspace,
            fixtures.ref('Environment Authority', 'EnvironmentRevision', 'merge-environment'),
            fixtures.ref(merge.HANDLING, 'DataHandlingPolicyRevision', 'merge-handling-policy'), coverage, (),
        )
        selected, observations = [], []
        self.safety_evidence = None
        roles = (
            ('privacy', 'Privacy Access Authority', 'PrivacyBasisDecision'),
            ('lifecycle', 'Data Lifecycle Authority', 'DataRetentionDecision'),
            ('export', 'Export Governance Authority', 'ExportEligibilityDecision'),
            ('content-safety', 'Content Safety Authority', 'ContentSafetyDecision'),
        )
        for role, owner, kind in roles:
            rule = fixtures.ref(owner, 'HandlingPredicateRule', role + '-rule')
            safety = role == 'content-safety'
            if safety and not content_safety:
                selected.append(handling.PredicateSelection(role, rule, None))
                observations.append(None)
                continue
            outcome = (outcomes or {}).get(role, 'satisfied' if safety else 'allowed')
            source = fixtures.source(owner, kind, role + '-decision')
            choice = handling.PredicateSelection(role, rule, source)
            fields = (
                choice, self.action, self.handling_selection.representation, self.handling_selection.destination,
                self.handling_selection.environment, coverage, 'current', outcome,
            )
            if safety:
                context = self.make_safety_context(request)
                observation = handling.ContentSafetyObservation(
                    *fields, tuple(choice.source for choice in selected), context, 10, 20,
                )
                observation = self.rehash_content_safety(observation)
                source = observation.selection.source
                self.safety_evidence = handling.ContentSafetyEvidence(
                    self.action, context, 'current', 15, source.cut, (source.subject,),
                )
            else:
                digest = handling.predicate_digest(self.handling_selection, role, rule, outcome)
                source = replace(source, subject=replace(source.subject, digest=digest))
                observation = handling.PredicateObservation(*fields)
                observation = replace(observation, selection=replace(choice, source=source))
            selected.append(observation.selection)
            observations.append(observation)
        self.handling_selection = replace(self.handling_selection, predicates=tuple(selected))
        self.handling_predicates = tuple(observations)
        self.classifications = tuple(handling.ClassificationObservation(
            item, entry.source, self.handling_selection.representation, self.action, 'current', 'classified',
        ) for entry in coverage for item in entry.classifications)
        position = self.positions['handling']
        source = self.sources[position]
        source = replace(source, subject=replace(source.subject, digest=handling.handling_digest(
            self.handling_selection, handling_outcome,
        )))
        self.sources = self.sources[:position] + (source,) + self.sources[position + 1:]
        self.authorization = model.AuthorizationSelection(
            fixtures.source(merge.AUTHORIZATION, 'OperationAuthorizationDecision', 'merge-oad'),
            fixtures.source(merge.AUTHORIZATION, 'WorkspacePredicateApplicability', 'applicability'),
            self.sources,
        )
        self.applicability = model.ApplicabilityObservation(
            self.authorization.applicability, self.action, self.sources[self.positions['policy']],
            (True,) * len(self.sources), 'current',
        )
        self.decision = model.AuthorizationObservation(
            self.authorization.decision, self.action, self.authorization.applicability,
            self.without_credential(self.sources), 'current', 'authorized',
        )
        self.predicates = tuple(model.PredicateObservation(source, self.action, 'current', positive)
                                for source, (_, _, _, positive, _) in zip(self.sources, model.PREDICATES))
        credential = self.positions['credential']
        self.predicates = self.predicates[:credential] + (model.CredentialObservation(
            self.sources[credential], self.action, 'current', 'granted', self.authorization.decision,
            self.sources[self.positions['approval']],
        ),) + self.predicates[credential + 1:]
        self.predicates = self.predicates[:position] + (model.HandlingObservation(
            source, self.action, 'current', handling_outcome, self.handling_selection,
        ),) + self.predicates[position + 1:]

    def without_credential(self, sources):
        index = self.positions['credential']
        return sources[:index] + sources[index + 1:]

    @staticmethod
    def make_safety_context(request):
        roles = []
        for index, cut in enumerate(request.contribution_cuts):
            source = fixtures.source(merge.CONTEXT, 'ContextContentRole', f'role-{index}')
            source = replace(source, subject=replace(source.subject, digest=handling.content_role_digest(cut, 'data')))
            roles.append(handling.DeclaredContentRole(source, cut, 'data'))
        return handling.ContentSafetyContext(
            tuple(roles), fixtures.source(merge.CONTEXT, 'InstructionPrecedence', 'merge-precedence'),
        )

    @staticmethod
    def make_context(request, *, cross_workspace):
        lineage = request.boundary
        peer = replace(request.workspace, identity=replace(request.workspace.identity, local_identity='peer'))
        contributions = []
        for index, cut in enumerate(request.contribution_cuts):
            workspace = peer if index == 0 and cross_workspace else request.workspace
            head = (fixtures.ref(merge.CONTEXT, 'WorkspaceRevision', 'peer-head') if workspace == peer
                    else request.expected_head)
            item = model.Contribution(
                cut, workspace, head, lineage.business_application,
                lineage.client_application, lineage.tenant, lineage.principal,
                fixtures.ref(merge.CONTEXT, 'WorkspaceVisibility', 'visibility'),
                fixtures.ref(merge.CONTEXT, 'WorkspaceContributionProvenance', 'provenance'),
            )
            contributions.append(replace(item, cut=replace(cut, digest=model.contribution_digest(item))))
        return model.ContextSelection(
            merge.Source(request.expected_head, fixtures.ref(merge.CONTEXT, 'SourceCut', 'head-cut')),
            fixtures.source(merge.CONTEXT, 'WorkspaceMergeCoverage', 'coverage'),
            merge.Source(request.policy, fixtures.ref(request.policy.issuer, 'SourceCut', 'policy-cut')),
            tuple(contributions),
            fixtures.source(merge.CONTEXT, 'WorkspaceLineageCompatibility', 'compatibility') if cross_workspace else None,
        )

    def compare(self, *, admission_records=None, **changes):
        options = dict(fence=self.endpoint.fence, installations=self.endpoint.installations,
                       authorization=self.authorization, decision=self.decision, applicability=self.applicability,
                       predicates=self.predicates, context=self.context, context_observation=self.context_observation,
                       handling_selection=self.handling_selection, classifications=self.classifications,
                       handling_predicates=self.handling_predicates, safety_evidence=self.safety_evidence)
        options.update(changes)
        records = self.records if admission_records is None else admission_records
        result = model.compare_merge_action(self.action, self.action, *records, **options)
        self.assertFalse(result.mutation_granted)
        self.assertIsNone(result.historical_receipt)
        return result

    def test_all_applicable_current_predicates_and_workspace_preconditions_match(self):
        self.assertEqual(self.compare().reason, 'workspace-merge-preconditions')

    def compare_handling(self, content, **changes):
        position = self.positions['handling']
        observed = self.predicates[:position] + (replace(self.predicates[position], request=content),) + (
            self.predicates[position + 1:]
        )
        return self.compare(predicates=observed, **changes)

    def compare_reselected_handling(self, content, observations, **changes):
        position = self.positions['handling']
        original = self.predicates[position]
        digest = handling.handling_digest(content, original.outcome)
        source = replace(original.source, subject=replace(original.source.subject, digest=digest))
        observed = replace(original, request=content, source=source)
        sources = (*self.sources[:position], source, *self.sources[position + 1:])
        return self.compare(
            handling_selection=content, handling_predicates=observations,
            predicates=(*self.predicates[:position], observed, *self.predicates[position + 1:]),
            authorization=replace(self.authorization, predicates=sources),
            decision=replace(self.decision, predicates=self.without_credential(sources)),
            **changes,
        )

    def test_handling_must_match_independently_selected_scope_and_immutable_body(self):
        selected = self.handling_selection
        self.assertEqual(self.compare(handling_selection=None).reason, 'workspace-handling-selection')
        for change in (
            dict(representation='unselected-representation'),
            dict(destination=replace(selected.destination, revision='other')),
            dict(environment=replace(selected.environment, revision='other')),
            dict(policy=replace(selected.policy, revision='other')),
            dict(merge_request=replace(selected.merge_request, purpose='different purpose')),
        ):
            with self.subTest(change=change):
                changed = replace(selected, **change)
                result = self.compare_handling(changed)
                self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-content'))
        changed = replace(selected, representation='altered-in-both-inputs')
        self.assertEqual(self.compare_handling(changed, handling_selection=changed).reason,
                         'workspace-handling-content')

    def test_contribution_coverage_must_be_complete_ordered_and_unique(self):
        selected = self.handling_selection
        first, second = selected.coverage
        for coverage in ((first,), (second, first), (first, first),
                         (replace(first, classifications=()), second),
                         (replace(first, classifications=first.classifications[:1] * 2), second),
                         (first, replace(second, classifications=first.classifications))):
            with self.subTest(coverage=coverage):
                changed = replace(selected, coverage=coverage)
                result = self.compare_handling(changed, handling_selection=changed)
                self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-selection'))

    def test_handling_content_binds_classification_decision_and_output_order(self):
        selected = self.handling_selection
        first, second = selected.coverage
        original = first.classifications[0]
        for classifications in (first.classifications[::-1],
                                (replace(original, outputs=original.outputs[::-1]), first.classifications[1])):
            with self.subTest(classifications=classifications):
                changed = replace(selected, coverage=(replace(first, classifications=classifications), second))
                result = self.compare_handling(changed, handling_selection=changed)
                self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-content'))

    def test_current_classifications_must_match_each_original_cut_and_action(self):
        first, *rest = self.classifications
        self.assertEqual(self.compare(classifications=tuple(rest)).reason, 'workspace-classification-coverage')
        decision = first.classification.decision
        for change in (
            dict(action=replace(self.action, sequence=self.action.sequence - 1)),
            dict(outcome='unresolved'), dict(state='stale'),
            dict(source=rest[-1].source), dict(representation='other'),
            dict(classification=replace(first.classification, decision=replace(
                decision, cut=replace(decision.cut, revision='old'),
            ))),
            dict(classification=replace(first.classification, outputs=first.classification.outputs[::-1])),
        ):
            with self.subTest(change=change):
                result = self.compare(classifications=(replace(first, **change), *rest))
                self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-classification-observation'))

    def test_each_applicable_predicate_requires_the_same_ordered_classification_coverage(self):
        for index, role in enumerate(('privacy', 'lifecycle', 'export', 'content-safety')):
            observation = self.handling_predicates[index]
            first, second = observation.coverage
            classification, *rest = first.classifications
            altered = replace(classification, outputs=classification.outputs[::-1])
            for changed in (None, replace(observation, coverage=(first,)),
                            replace(observation, coverage=(second, first)),
                            replace(observation, coverage=(replace(first, classifications=(altered, *rest)), second))):
                with self.subTest(role=role, changed=changed):
                    inputs = (*self.handling_predicates[:index], changed, *self.handling_predicates[index + 1:])
                    result = self.compare(handling_predicates=inputs)
                    self.assertEqual((result.state, result.reason), ('unresolved', f'workspace-handling-{role}'))

    def test_predicate_must_match_its_original_rule_cut_action_and_scope(self):
        first, *rest = self.handling_predicates
        selected = first.selection
        for change in (
            dict(selection=replace(selected, rule=replace(selected.rule, revision='old'))),
            dict(selection=replace(selected, source=replace(selected.source, cut=replace(selected.source.cut, revision='old')))),
            dict(action=replace(self.action, sequence=self.action.sequence - 1)),
            dict(destination=replace(first.destination, revision='past')),
            dict(environment=replace(first.environment, revision='past')),
            dict(representation='another'), dict(state='stale'), dict(outcome='denied'),
        ):
            with self.subTest(change=change):
                result = self.compare(handling_predicates=(replace(first, **change), *rest))
                self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-privacy'))

    def test_content_safety_exclusion_requires_its_explicit_selected_rule(self):
        included = self.handling_predicates[-1]
        self.prepare_handling(self.action.merge.request, content_safety=False)
        self.assertEqual(self.compare().state, 'revalidated')
        self.assertEqual(self.compare(handling_predicates=(*self.handling_predicates[:-1], included)).reason,
                         'workspace-handling-content-safety')
        selected = self.handling_selection
        incomplete = replace(selected, predicates=selected.predicates[:-1])
        self.assertEqual(self.compare_handling(incomplete, handling_selection=incomplete).reason,
                         'workspace-handling-selection')

    def test_each_predicate_requires_its_own_upstream_decision_owner(self):
        selected = self.handling_selection
        for index, original in enumerate(selected.predicates):
            for issuer in (merge.AUTHORIZATION, merge.HANDLING, selected.predicates[index - 1].source.subject.issuer):
                with self.subTest(role=original.role, issuer=issuer):
                    wrong_source = fixtures.source(issuer, original.source.subject.kind, 'other-issuer')
                    wrong_choice = replace(original, source=wrong_source)
                    observation = self.handling_predicates[index]
                    if original.role == 'content-safety':
                        digest = handling.content_safety_digest(selected, replace(observation, selection=wrong_choice))
                    else:
                        digest = handling.predicate_digest(selected, original.role, original.rule, observation.outcome)
                    wrong_choice = replace(wrong_choice, source=replace(
                        wrong_source, subject=replace(wrong_source.subject, digest=digest),
                    ))
                    choices = (*selected.predicates[:index], wrong_choice, *selected.predicates[index + 1:])
                    changed = replace(selected, predicates=choices)
                    observations = list(self.handling_predicates)
                    observations[index] = replace(observation, selection=wrong_choice)
                    result = self.compare_reselected_handling(changed, tuple(observations))
                    self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-selection'))

    def compare_content_safety(self, observation, *, rebind=False, **changes):
        if not rebind:
            return self.compare(handling_predicates=(*self.handling_predicates[:-1], observation), **changes)
        source = observation.selection.source
        changes.setdefault('safety_evidence', replace(self.safety_evidence, head_cut=source.cut,
                                                      current_heads=(source.subject,)))
        content = replace(self.handling_selection, predicates=(*self.handling_selection.predicates[:-1],
                                                               observation.selection))
        return self.compare_reselected_handling(content, (*self.handling_predicates[:-1], observation), **changes)

    def rehash_content_safety(self, observation):
        digest = handling.content_safety_digest(self.handling_selection, observation)
        source = observation.selection.source
        source = replace(source, subject=replace(source.subject, digest=digest))
        return replace(observation, selection=replace(observation.selection, source=source))

    def test_content_safety_requires_its_native_outcome_and_observation_type(self):
        original = self.handling_predicates[-1]
        self.assertEqual(original.selection.source.subject.kind, 'ContentSafetyDecision')
        self.assertEqual(original.outcome, 'satisfied')
        self.assertEqual(self.compare().state, 'revalidated')
        for outcome in ('allowed', 'unresolved'):
            with self.subTest(outcome=outcome):
                changed = self.rehash_content_safety(replace(original, outcome=outcome))
                result = self.compare_content_safety(changed, rebind=True)
                self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-content-safety'))
        generic = handling.PredicateObservation(original.selection, self.action, original.representation,
                                                 original.destination, original.environment, original.coverage,
                                                 'current', 'satisfied')
        self.assertEqual(self.compare_content_safety(generic).state, 'unresolved')

    def test_content_safety_must_bind_each_exact_upstream_even_after_rehashing(self):
        original = self.handling_predicates[-1]
        inputs = original.upstream
        for index, source in enumerate(inputs):
            for changed in (replace(source, subject=replace(source.subject, revision='old')),
                            replace(source, cut=replace(source.cut, revision='old')),
                            self.authorization.decision, self.sources[self.positions['handling']],
                            original.selection.source):
                with self.subTest(index=index, changed=changed):
                    upstream = (*inputs[:index], changed, *inputs[index + 1:])
                    observation = self.rehash_content_safety(replace(original, upstream=upstream))
                    result = self.compare_content_safety(observation, rebind=True)
                    self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-content-safety'))
        for upstream in (inputs[::-1], inputs[:-1], (*inputs, inputs[0])):
            with self.subTest(upstream=upstream):
                observation = self.rehash_content_safety(replace(original, upstream=upstream))
                self.assertEqual(self.compare_content_safety(observation, rebind=True).state, 'unresolved')

    def test_content_safety_cannot_replay_the_digest_under_another_revision(self):
        original = self.handling_predicates[-1]
        source = original.selection.source
        newer = replace(source, subject=replace(source.subject, revision='new'))
        changed = replace(original, selection=replace(original.selection, source=newer))
        result = self.compare_content_safety(changed, rebind=True)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-content-safety'))

    def assert_content_safety_unresolved(self, result):
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-content-safety'))

    def test_content_safety_requires_exact_bp01_roles_and_precedence_for_the_action(self):
        original = self.handling_predicates[-1]
        evidence = self.safety_evidence
        context = evidence.context
        first, second = context.roles
        claimed_role = replace(first, role='instruction')
        revised = replace(context.precedence.subject, revision='new')
        changed_precedence = replace(context, precedence=replace(context.precedence, subject=revised))
        for observed in (None, replace(evidence, context_state='stale'),
                         replace(evidence, action=replace(self.action, sequence=self.action.sequence + 1)),
                         replace(evidence, context=changed_precedence),
                         replace(evidence, context=replace(context, roles=(claimed_role, second))),
                         replace(evidence, context=replace(context, roles=(second, first))),
                         replace(evidence, context=replace(context, roles=(first,)))):
            with self.subTest(evidence=observed):
                self.assert_content_safety_unresolved(self.compare(safety_evidence=observed))
        changed = self.rehash_content_safety(replace(original, context=changed_precedence))
        self.assert_content_safety_unresolved(self.compare_content_safety(changed, rebind=True))

    def test_content_safety_cannot_infer_role_from_rehashed_safety_decision(self):
        original = self.handling_predicates[-1]
        first, second = original.context.roles
        changed_context = replace(original.context, roles=(replace(first, role='instruction'), second))
        changed = self.rehash_content_safety(replace(original, context=changed_context))
        source = changed.selection.source
        evidence = replace(self.safety_evidence, context=changed_context, current_heads=(source.subject,))
        self.assert_content_safety_unresolved(self.compare_content_safety(changed, rebind=True, safety_evidence=evidence))

    def test_content_safety_uses_the_action_time_and_exact_unique_current_head(self):
        evidence = self.safety_evidence
        head, = evidence.current_heads
        self.assertEqual(self.compare(safety_evidence=replace(evidence, observed_at=10)).state, 'revalidated')
        self.assertEqual(self.compare(safety_evidence=replace(evidence, observed_at=19)).state, 'revalidated')
        for observed in (replace(evidence, observed_at=9), replace(evidence, observed_at=20),
                         replace(evidence, observed_at=True), replace(evidence, current_heads=()),
                         replace(evidence, current_heads=(head, head)),
                         replace(evidence, current_heads=(replace(head, revision='new'),)),
                         replace(evidence, head_cut=replace(evidence.head_cut, revision='old'))):
            with self.subTest(evidence=observed):
                self.assert_content_safety_unresolved(self.compare(safety_evidence=observed))

    def test_content_safety_validity_is_part_of_the_decision_digest(self):
        original = self.handling_predicates[-1]
        changed = replace(original, expires_at=30)
        evidence = replace(self.safety_evidence, observed_at=25)
        self.assert_content_safety_unresolved(self.compare_content_safety(changed, safety_evidence=evidence))
        refreshed = self.rehash_content_safety(changed)
        evidence = replace(evidence, current_heads=(refreshed.selection.source.subject,))
        self.assertEqual(self.compare_content_safety(refreshed, rebind=True, safety_evidence=evidence).state, 'revalidated')

    def test_oversized_content_safety_expiry_is_rejected_before_serialization(self):
        decision = self.handling_predicates[-1]
        for expiry in (2**63, 10**5000):
            with self.subTest(expiry_bits=expiry.bit_length()):
                self.assert_content_safety_unresolved(self.compare_content_safety(replace(decision, expires_at=expiry)))

    def test_confirmed_handling_denial_requires_exact_body_and_current_evidence(self):
        for role in ('privacy', 'lifecycle', 'export', 'content-safety'):
            with self.subTest(role=role):
                self.prepare_handling(self.action.merge.request, handling_outcome='denied', outcomes={role: 'denied'})
                result = self.compare()
                self.assertEqual((result.state, result.reason), ('blocked', 'workspace-predicate-handling'))
                conflicting = replace(self.handling_selection, environment=replace(self.handling_selection.environment,
                                                                                  revision='other'))
                result = self.compare_handling(conflicting)
                self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-handling-content'))
                self.assertEqual(self.compare(handling_predicates=None).state, 'unresolved')
                self.assertEqual(self.compare(classifications=None).state, 'unresolved')

    def test_disagreement_or_unknown_in_predicates_cannot_confirm_a_handling_outcome(self):
        for outcome, predicates, reason in (
            ('denied', {}, 'workspace-handling-outcome-conflict'),
            ('allowed', {'privacy': 'denied'}, 'workspace-handling-outcome-conflict'),
            ('denied', {'privacy': 'denied', 'export': 'unresolved'}, 'workspace-handling-export'),
            ('allowed', {'export': 'unresolved'}, 'workspace-handling-export'),
            ('unresolved', {}, 'workspace-predicate-handling'),
        ):
            with self.subTest(outcome=outcome, predicates=predicates):
                self.prepare_handling(self.action.merge.request, handling_outcome=outcome, outcomes=predicates)
                result = self.compare()
                self.assertEqual((result.state, result.reason), ('unresolved', reason))

    def test_missing_denied_or_stale_predicates_independently_stop_the_same_action(self):
        for role, index in self.positions.items():
            valid = self.predicates[index]
            for changed, state in (
                (None, 'unresolved'), (replace(valid, outcome='denied'), 'unresolved' if role == 'handling' else 'blocked'),
                (replace(valid, outcome='unresolved'), 'unresolved'), (replace(valid, state='stale'), 'unresolved'),
                (replace(valid, source=replace(valid.source, cut=replace(valid.source.cut, revision='old'))),
                 'unresolved'),
                (replace(valid, action=replace(valid.action, sequence=valid.action.sequence + 1)), 'unresolved'),
            ):
                with self.subTest(role=role, changed=changed):
                    observed = self.predicates[:index] + (changed,) + self.predicates[index + 1:]
                    result = self.compare(predicates=observed)
                    reason = ('workspace-handling-content' if role == 'handling' and changed is not None
                              and changed.outcome != valid.outcome else 'workspace-predicate-' + role)
                    self.assertEqual((result.state, result.reason), (state, reason))

    def test_final_oad_requires_current_original_decision_for_the_exact_action(self):
        for decision, reason in (
            (replace(self.decision, outcome='denied'), 'workspace-authorization-outcome'),
            (replace(self.decision, outcome='unresolved'), 'workspace-authorization-outcome'),
            (replace(self.decision, state='revoked'), 'workspace-authorization-observation'),
            (replace(self.decision, action=replace(self.action, sequence=12)), 'workspace-authorization-observation'),
            (replace(self.decision, applicability=replace(self.authorization.applicability,
             cut=replace(self.authorization.applicability.cut, revision='old'))), 'workspace-authorization-observation'),
            (replace(self.decision, predicates=self.decision.predicates[:-1] + (replace(self.sources[-1],
             subject=replace(self.sources[-1].subject, revision='other')),)), 'workspace-authorization-observation'),
        ):
            with self.subTest(decision=decision):
                self.assertEqual(self.compare(decision=decision).reason, reason)

    def test_matching_oad_handling_reference_must_have_canonical_nested_fields(self):
        class NonCanonicalRevision(str):
            pass

        source = self.decision.predicates[-1]
        malformed = replace(source, cut=replace(source.cut, revision=NonCanonicalRevision(source.cut.revision)))
        self.assertEqual(malformed, source)
        decision = replace(self.decision, predicates=(*self.decision.predicates[:-1], malformed))
        result = self.compare(decision=decision)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-authorization-observation'))

    def test_pending_classification_action_cannot_carry_a_receipt(self):
        class PlaceholderReceipt:
            def __eq__(self, other):
                return other is None

        first, *rest = self.classifications
        action = replace(self.action, receipt=PlaceholderReceipt())
        self.assertEqual(action, self.action)
        result = self.compare(classifications=(replace(first, action=action), *rest))
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-classification-observation'))

    def without_conditional_predicates(self):
        excluded = {self.positions[role] for role in ('approval', 'credential', 'sharing')}
        sources = tuple(None if index in excluded else source for index, source in enumerate(self.sources))
        predicates = tuple(None if index in excluded else obs for index, obs in enumerate(self.predicates))
        selection = replace(self.authorization, predicates=sources)
        return dict(authorization=selection, decision=replace(self.decision, predicates=self.without_credential(sources)),
                    applicability=replace(self.applicability, required=tuple(source is not None for source in sources)),
                    predicates=predicates)

    def test_independent_policy_can_select_conditional_inputs(self):
        args = self.without_conditional_predicates()
        applicability = args.pop('applicability')
        self.assertEqual(self.compare(applicability=applicability, **args).state, 'revalidated')
        self.assertEqual(self.compare(**args).reason, 'workspace-predicate-applicability')
        self.assertEqual(self.compare(applicability=replace(applicability, state='unknown'), **args).reason,
                         'workspace-predicate-applicability')
        self.assertEqual(self.compare(applicability=replace(applicability, policy=replace(
            applicability.policy, cut=replace(applicability.policy.cut, revision='stale'),
        )), **args).reason, 'workspace-predicate-applicability')

    def test_cross_workspace_requires_compatibility_and_sharing(self):
        self.prepare(cross_workspace=True)
        self.assertEqual(self.compare().state, 'revalidated')
        self.assertEqual(self.compare(**self.without_conditional_predicates()).reason, 'workspace-predicate-sharing')
        for outcome, state in (('incompatible', 'blocked'), ('unknown', 'unresolved')):
            with self.subTest(outcome=outcome):
                evidence = replace(self.context_observation, compatibility=outcome)
                result = self.compare(context_observation=evidence)
                self.assertEqual((result.state, result.reason), (state, 'workspace-contribution-compatibility'))
        stale = replace(self.context_observation, compatibility_state='stale')
        self.assertEqual(self.compare(context_observation=stale).reason, 'workspace-contribution-compatibility')
        missing = replace(self.context, compatibility=None)
        self.assertEqual(self.compare(context=missing, context_observation=replace(
            self.context_observation, inputs=missing,
        )).reason, 'workspace-contribution-compatibility')
        drifted_source = replace(self.context.compatibility, cut=replace(self.context.compatibility.cut, revision='other'))
        drifted = replace(self.context_observation, inputs=replace(self.context, compatibility=drifted_source))
        self.assertEqual(self.compare(context_observation=drifted).reason, 'workspace-context-inputs')

    def test_credential_consumes_exact_upstream_oad_and_approval(self):
        other = replace(self.authorization.decision, subject=replace(
            self.authorization.decision.subject, revision='another',
        ))
        selection = replace(self.authorization, decision=other)
        result = self.compare(authorization=selection, decision=replace(self.decision, source=other))
        self.assertEqual(result.reason, 'workspace-credential-authorization')
        position = self.positions['credential']
        predicates = self.predicates[:position] + (replace(self.predicates[position], approval=None),) + (
            self.predicates[position + 1:]
        )
        self.assertEqual(self.compare(predicates=predicates).reason, 'workspace-credential-authorization')

    def test_credential_requires_the_original_bp03_issuer(self):
        position = self.positions['credential']
        self.assertEqual(self.sources[position].subject.issuer, 'BP03 Credential Authority')
        self.assertEqual(self.compare().state, 'revalidated')
        borrowed = fixtures.source('Credential Authority', 'CredentialGrant', 'credential')
        sources = self.sources[:position] + (borrowed,) + self.sources[position + 1:]
        predicates = self.predicates[:position] + (replace(self.predicates[position], source=borrowed),
                                                 ) + self.predicates[position + 1:]
        result = self.compare(authorization=replace(self.authorization, predicates=sources), predicates=predicates)
        self.assertEqual(result.reason, 'workspace-authorization-selection')

    def test_upstream_predicates_cannot_consume_the_downstream_oad(self):
        for role in ('work-order-grant', 'run-grant', 'handling'):
            with self.subTest(role=role):
                position = self.positions[role]
                original = self.predicates[position]
                cyclic = model.CredentialObservation(original.source, original.action, original.state,
                                                     original.outcome, self.authorization.decision, None)
                observed = self.predicates[:position] + (cyclic,) + self.predicates[position + 1:]
                self.assertEqual(self.compare(predicates=observed).reason, 'workspace-predicate-' + role)

    def test_context_reads_target_head_full_contribution_set_and_merge_policy(self):
        for context in (
            replace(self.context, contributions=self.context.contributions[:-1]),
            replace(self.context, contributions=self.context.contributions[::-1]),
            replace(self.context, head=replace(self.context.head,
                                              subject=replace(self.context.head.subject, revision='new'))),
            replace(self.context, policy=replace(self.context.policy,
                                                subject=replace(self.context.policy.subject, revision='new'))),
        ):
            with self.subTest(context=context):
                observed = replace(self.context_observation, inputs=context)
                self.assertEqual(self.compare(context=context, context_observation=observed).reason,
                                 'workspace-context-inputs')

    def test_context_predicates_each_fail_at_the_action(self):
        for field, value, reason in (
            ('head_state', 'stale', 'workspace-context-head'),
            ('coverage_state', 'revoked', 'workspace-context-coverage'),
            ('coverage_outcome', 'incomplete', 'workspace-context-coverage'),
            ('policy_state', 'unknown', 'workspace-context-policy'),
            ('policy_outcome', 'denied', 'workspace-context-policy'),
        ):
            with self.subTest(field=field):
                observed = replace(self.context_observation, **{field: value})
                self.assertEqual(self.compare(context_observation=observed).reason, reason)
        changed = replace(self.context_observation, action=replace(self.action, source=replace(
            self.action.source, cut=replace(self.action.source.cut, revision='later'),
        )))
        self.assertEqual(self.compare(context_observation=changed).reason, 'workspace-context-inputs')

    def test_context_policy_cannot_authorize_cross_client_or_tenant(self):
        original = self.context.contributions[0]
        for field in ('client_application', 'tenant'):
            with self.subTest(field=field):
                changed = replace(original, **{field: replace(getattr(original, field), local_identity='other')})
                changed = replace(changed, cut=replace(changed.cut, digest=model.contribution_digest(changed)))
                context = replace(self.context, contributions=(changed, *self.context.contributions[1:]))
                request = replace(self.action.merge.request, contribution_cuts=tuple(
                    item.cut for item in context.contributions
                ))
                self.action = replace(self.action, merge=replace(self.action.merge, request=request))
                self.records = tuple(replace(item, request=request) for item in self.records)
                self.prepare_handling(request)
                observed = replace(self.context_observation, inputs=context, action=self.action)
                self.assertEqual(self.compare(context=context, context_observation=observed).state, 'blocked')

    def test_immutable_contribution_cannot_change_workspace_or_governed_head(self):
        original = self.context.contributions[0]
        for field in ('workspace', 'head'):
            with self.subTest(field=field):
                changed = replace(original, **{field: replace(getattr(original, field), revision='other')})
                context = replace(self.context, contributions=(changed, *self.context.contributions[1:]))
                observed = replace(self.context_observation, inputs=context)
                self.assertEqual(self.compare(context=context, context_observation=observed).reason,
                                 'workspace-context-inputs')

    def test_positive_authorization_cannot_substitute_for_admission_or_fence(self):
        assignment, work, lease_use = self.records
        self.assertEqual(self.compare(admission_records=(replace(assignment, state='revoked'), work, lease_use)).reason,
                         'workspace-assignment-state')
        self.assertEqual(self.compare(installations=self.endpoint.installations[:1]).reason, 'workspace-fence-coverage')
