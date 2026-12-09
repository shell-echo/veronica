from dataclasses import replace
import unittest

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
        self.context_observation = model.ContextObservation(
            self.action, self.context, 'current', 'current', 'complete', 'current', 'allowed', 'current', 'compatible',
        )

    def without_credential(self, sources):
        index = self.positions['credential']
        return sources[:index] + sources[index + 1:]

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
                       predicates=self.predicates, context=self.context, context_observation=self.context_observation)
        options.update(changes)
        records = self.records if admission_records is None else admission_records
        result = model.compare_merge_action(self.action, self.action, *records, **options)
        self.assertFalse(result.mutation_granted)
        self.assertIsNone(result.historical_receipt)
        return result

    def test_all_applicable_current_predicates_and_workspace_preconditions_match(self):
        self.assertEqual(self.compare().reason, 'workspace-merge-preconditions')

    def test_missing_denied_or_stale_predicates_independently_stop_the_same_action(self):
        for role, index in self.positions.items():
            valid = self.predicates[index]
            for changed, state in (
                (None, 'unresolved'), (replace(valid, outcome='denied'), 'blocked'),
                (replace(valid, outcome='unresolved'), 'unresolved'), (replace(valid, state='stale'), 'unresolved'),
                (replace(valid, source=replace(valid.source, cut=replace(valid.source.cut, revision='old'))),
                 'unresolved'),
                (replace(valid, action=replace(valid.action, sequence=valid.action.sequence + 1)), 'unresolved'),
            ):
                with self.subTest(role=role, changed=changed):
                    observed = self.predicates[:index] + (changed,) + self.predicates[index + 1:]
                    result = self.compare(predicates=observed)
                    self.assertEqual((result.state, result.reason), (state, 'workspace-predicate-' + role))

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
                self.decision = replace(self.decision, action=self.action)
                self.applicability = replace(self.applicability, action=self.action)
                self.predicates = tuple(replace(item, action=self.action) for item in self.predicates)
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
