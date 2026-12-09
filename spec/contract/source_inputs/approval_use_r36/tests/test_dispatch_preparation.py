from dataclasses import asdict, replace
import hmac
import json
from pathlib import Path
import sys
import unittest

import consumption as c
import test_consumer as fixtures
from test_allocation import ref

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'dispatch_r36'))
try:
    from dispatch import AuthorityInputs, LINEAGE, Reconciliation, Registry, Request
    from dispatch_preparation import LocalOADRegistry, SourceProofs, source_proof_message
finally:
    sys.path.pop(0)


def reference(value):
    return json.dumps(asdict(value), sort_keys=True, separators=(',', ':'))


class DispatchPreparationTests(unittest.TestCase):
    keys = {'BP03 Authorization Authority': b'fixture-policy-key',
            'Data Handling Authority': b'fixture-handling-key'}

    def setUp(self):
        self.fixture = fixtures.ConsumerTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.local = self.fixture.fixture
        self.store = self.fixture.store
        _, self.arguments = self.fixture.issue_with_handling()
        self.use = self.arguments.pop('use')

    def prepare(self, *, use=None, verify_source=True, **changes):
        use = self.use if use is None else use
        selected = dict(
            operation_ref=reference(use.boundary.operation), operation_kind='capability-invocation',
            payload_digest=use.payload_digest, actor_ref=reference(use.actor),
            scope=('tenant', 'selected-tenant'),
            lineage=tuple((name, reference(getattr(use.boundary, name))) for name in LINEAGE),
            purpose='approved-purpose', provider_ref='provider/1', binding_ref='binding/1',
            configuration_ref='configuration/1', authentication_ref='auth/1', cursor_ref='cursor/1',
            runtime_ref='runtime/1', oad_ref=reference(use.oad), grant_ref='grant/1',
            lease_ref='lease/1', lease_generation=1, lease_token='lease-token/1',
        )
        selected.update(changes)
        inputs = AuthorityInputs(**selected, runtime_status='current', oad_status='current',
                                 grant_status='current', lease_status='current')
        verify = self.verify_source if verify_source is True else verify_source
        registry = LocalOADRegistry(inputs, store=self.store, selected_use=use, verify_source=verify)
        request = Request(**selected, command='begin', request_ref='begin/1', idempotency='begin/1',
                          expected_current=None, now=1)
        return registry, request

    @classmethod
    def verify_source(cls, owner, message, proof):
        return hmac.compare_digest(hmac.digest(cls.keys[owner], message, 'sha256'), proof)

    def proved(self, request, arguments=None):
        if arguments is None:
            arguments = self.arguments
        observation = arguments['observed']
        proofs = SourceProofs(
            hmac.digest(self.keys['BP03 Authorization Authority'],
                        source_proof_message(request, observation, 'applicability'), 'sha256'),
            hmac.digest(self.keys['Data Handling Authority'],
                        source_proof_message(request, observation, 'handling'), 'sha256'),
        )
        return arguments | {'source_proofs': proofs}

    def test_new_attempt_composes_two_checks_without_granting_an_effect(self):
        registry, request = self.prepare()
        self.assertIsInstance(registry, Registry)
        before = self.local.snapshot()

        prepared = registry.begin(request, **self.proved(request))

        self.assertTrue(prepared.attempt_created)
        self.assertEqual((prepared.disposition, prepared.outcome), ('possibly_dispatched', 'unknown'))
        self.assertFalse(prepared.physical_call or prepared.physical_effect or prepared.semantic_completion)
        self.assertEqual(self.local.snapshot(), before)

    def test_each_source_proof_must_verify_under_its_original_owner(self):
        registry, request = self.prepare()
        valid = self.proved(request)
        proofs = valid['source_proofs']
        before = registry.knowledge(), self.local.snapshot()

        for evidence, reason in (
            (None, 'dispatch-source-proof-unavailable'),
            (replace(proofs, handling=b''), 'dispatch-source-proof-unavailable'),
            (replace(proofs, applicability=b'wrong'), 'dispatch-source-proof-unverified'),
            (replace(proofs, handling=b'wrong'), 'dispatch-source-proof-unverified'),
            (SourceProofs(proofs.handling, proofs.applicability), 'dispatch-source-proof-unverified'),
        ):
            with self.subTest(reason=reason, evidence=evidence):
                result = registry.begin(request, **(valid | {'source_proofs': evidence}))
                self.assertEqual(result.reason, reason)
                self.assertFalse(result.attempt_created)
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

        unavailable, _ = self.prepare(verify_source=None)
        self.assertEqual(unavailable.begin(request, **valid).reason, 'dispatch-source-proof-unavailable')
        self.assertTrue(registry.begin(request, **valid).attempt_created)

    def test_matching_handling_observations_cannot_reuse_proof_after_ref_drift(self):
        registry, request = self.prepare()
        valid = self.proved(request)
        old = valid['observed']
        current = old.handling.current
        changed = replace(current, observation=replace(current.observation, revision='different-observation'))
        drifted = replace(old, current=tuple(changed if item == current else item for item in old.current),
                          handling=replace(old.handling, current=changed))
        before = registry.knowledge(), self.local.snapshot()

        result = registry.begin(request, **(valid | {'expected_observation': drifted, 'observed': drifted}))

        self.assertEqual(result.reason, 'dispatch-source-proof-unverified')
        self.assertFalse(result.attempt_created)
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

    def test_source_proof_requires_well_formed_unicode_in_the_request(self):
        registry, request = self.prepare()
        request = replace(request, request_ref='begin/\U0001f4c4')
        valid = self.proved(request)
        invalid = replace(request, request_ref='begin/\ud800')
        before = registry.knowledge()

        result = registry.begin(invalid, **valid)

        self.assertEqual(result.reason, 'dispatch-source-proof-unavailable')
        self.assertEqual(registry.knowledge(), before)
        self.assertTrue(registry.begin(request, **valid).attempt_created)

    def test_same_registry_rejects_a_nested_request_while_verifying(self):
        nested_results = []
        verify_nested = True

        def verify(owner, message, proof):
            nonlocal verify_nested
            if owner == 'BP03 Authorization Authority' and verify_nested:
                verify_nested = False
                nested = replace(request, request_ref='begin/nested', idempotency='begin/nested')
                nested_results.append(registry.begin(nested, **self.proved(nested)))
            return self.verify_source(owner, message, proof)

        registry, request = self.prepare(verify_source=verify)
        result = registry.begin(request, **self.proved(request))

        self.assertEqual([nested.reason for nested in nested_results], ['dispatch-source-verification-in-progress'])
        self.assertTrue(result.attempt_created)
        self.assertEqual(len(registry.knowledge()['attempts']), 1)

    def test_oad_restriction_observed_during_verification_blocks_new_attempt(self):
        restriction = self.local.fixture.inputs()
        disposition = self.store.read_oad_disposition(self.use.oad)
        command = replace(restriction['request'], expected_watermark=disposition.watermark)
        selected = replace(restriction['expected_restriction'], oad=self.use.oad)

        def verify(owner, message, proof):
            verified = self.verify_source(owner, message, proof)
            if owner == 'Data Handling Authority' and verified:
                self.store.restrict_oad(**(restriction | dict(
                    request=command, expected_request=command, expected_restriction=selected,
                    observed_restriction=selected,
                )))
            return verified

        registry, request = self.prepare(verify_source=verify)
        before = registry.knowledge()
        result = registry.begin(request, **self.proved(request))

        self.assertEqual(result.reason, 'dispatch-oad-cut-changed')
        self.assertFalse(result.attempt_created)
        self.assertEqual(registry.knowledge(), before)
        self.assertEqual(self.store.read_oad_disposition(self.use.oad).state, 'restricted')

    def test_missing_or_unproved_observation_leaves_request_available(self):
        registry, request = self.prepare()
        observed = replace(self.arguments['observed'], ordering='unknown')
        for arguments in ({}, self.arguments | {'observed': observed}):
            self.assertEqual(registry.apply(request, **arguments).reason, 'use-observation')
            self.assertEqual(registry.knowledge()['attempts'], ())
            self.assertIsNone(registry.knowledge()['current'])
        self.assertTrue(registry.apply(request, **self.proved(request)).attempt_created)

    def test_missing_required_input_stops_attempt_with_a_consistent_local_oad(self):
        handling = ref('DataHandlingDecision', 'Data Handling Authority', 'required-handling')
        args = self.fixture.inputs(required_current_subjects=(handling,))
        registry, request = self.prepare(use=args.pop('use'))
        before = registry.knowledge(), self.local.snapshot()

        answer = registry.begin(request, **args)

        self.assertEqual((answer.state, answer.reason), ('unresolved', 'oad-required-current-input'))
        self.assertFalse(answer.attempt_created or answer.physical_effect)
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

    def test_dispatch_requires_the_current_allowed_handling_outcome(self):
        registry, request = self.prepare()
        before = registry.knowledge(), self.local.snapshot()
        original = self.arguments['observed']
        for handling, reason in (
            (None, 'oad-handling-observation'),
            (replace(original.handling, outcome='denied'), 'oad-handling-denied'),
            (replace(original.handling, outcome='unresolved'), 'oad-handling-unresolved'),
        ):
            with self.subTest(reason=reason):
                observation = replace(original, handling=handling)
                result = registry.begin(request, expected_observation=observation, observed=observation)
                self.assertEqual(result.reason, reason)
                self.assertFalse(result.attempt_created or result.physical_effect)
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

        self.assertTrue(registry.begin(request, **self.proved(request)).attempt_created)
        self.assertEqual(self.local.snapshot(), before[1])

    def test_dispatch_cannot_infer_inapplicability_from_a_legacy_oad(self):
        args = self.fixture.inputs()
        use = args.pop('use')
        self.assertEqual(self.store.check_oad_use(use, **args).state, 'revalidated')
        registry, request = self.prepare(use=use)
        before = registry.knowledge(), self.local.snapshot()

        result = registry.begin(request, **args)

        self.assertEqual((result.state, result.reason), ('unresolved', 'oad-handling-applicability'))
        self.assertFalse(result.attempt_created)
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

    def test_applicability_must_name_the_selected_handling_under_the_current_policy(self):
        registry, request = self.prepare()
        before = registry.knowledge(), self.local.snapshot()
        original = self.arguments['observed']
        applicable = original.handling_applicability
        for evidence, reason in (
            (None, 'oad-handling-applicability'),
            (replace(applicable, outcome='unresolved', handling=None), 'oad-handling-applicability'),
            (replace(applicable, outcome='inapplicable', handling=None), 'use-observation'),
            (replace(applicable, handling=replace(applicable.handling, revision='other')),
             'oad-handling-applicability-selection'),
            (replace(applicable, use=replace(applicable.use, handling_purpose='different-purpose')),
             'use-observation'),
            (replace(applicable, policy=replace(applicable.policy, disposition='revoked')), 'use-observation'),
        ):
            with self.subTest(reason=reason):
                observation = replace(original, handling_applicability=evidence)
                result = registry.begin(request, expected_observation=observation, observed=observation)
                self.assertEqual((result.state, result.reason), ('unresolved', reason))
                self.assertFalse(result.attempt_created)
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

        self.assertTrue(registry.begin(request, **self.proved(request)).attempt_created)

    def test_matching_bp04_inputs_cannot_change_the_selected_handling_purpose(self):
        registry, request = self.prepare(purpose='different-purpose')
        before = registry.knowledge(), self.local.snapshot()

        result = registry.begin(request, **self.arguments)

        self.assertEqual(result.reason, 'dispatch-oad-binding-mismatch')
        self.assertFalse(result.attempt_created or result.physical_effect)
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

    def test_matched_bp04_inputs_cannot_change_independent_oad_selection(self):
        changed_oad = replace(self.use.oad, revision='other')
        changed_operation = replace(self.use.boundary.operation, digest='sha256:' + 'e' * 64)
        changed_lineage = tuple(
            (name, reference(replace(self.use.boundary.tenant, namespace_owner='other')))
            if name == 'tenant' else (name, reference(getattr(self.use.boundary, name)))
            for name in LINEAGE
        )
        for field, value in (
            ('oad_ref', reference(changed_oad)),
            ('operation_ref', reference(changed_operation)),
            ('actor_ref', reference(replace(self.use.actor, space='other'))),
            ('lineage', changed_lineage),
            ('payload_digest', 'sha256:' + 'f' * 64),
            ('operation_kind', 'platform-technical-operation'),
        ):
            with self.subTest(field=field):
                registry, request = self.prepare(**{field: value})
                answer = registry.begin(request, **self.arguments)
                self.assertEqual(answer.reason, 'dispatch-oad-binding-mismatch')
                self.assertFalse(answer.attempt_created)
                self.assertEqual(registry.knowledge()['attempts'], ())

    def test_new_attempt_uses_original_bp04_checks(self):
        registry, request = self.prepare()
        request = replace(request, binding_ref='foreign-binding')
        answer = registry.begin(request, **self.arguments)
        self.assertEqual(answer.reason, 'malformed-dispatch-request')
        self.assertFalse(answer.attempt_created)

    def test_replay_after_restriction_returns_history_but_retry_checks_again(self):
        registry, request = self.prepare()
        first = registry.begin(request, **self.proved(request))
        self.assertTrue(first.attempt_created)
        restriction = self.local.fixture.inputs()
        disposition = self.store.read_oad_disposition(self.use.oad)
        command = replace(restriction['request'], expected_watermark=disposition.watermark)
        selected = replace(restriction['expected_restriction'], oad=self.use.oad)
        self.store.restrict_oad(**(restriction | dict(
            request=command, expected_request=command, expected_restriction=selected, observed_restriction=selected,
        )))

        replay = registry.begin(request)
        self.assertEqual((replay.current, replay.attempt_ref), (first.current, first.attempt_ref))
        self.assertFalse(replay.attempt_created or replay.retry_permitted)

        retry = self.reconciled_retry(registry, request, first)
        before = registry.knowledge()
        self.assertEqual(registry.begin(retry, **self.arguments).reason, 'oad-restricted')
        self.assertEqual(registry.knowledge(), before)

    def reconciled_retry(self, registry, request, first):
        reconciliation = Reconciliation(
            'reconciliation/1', 'BP04 Dispatch Reliability Authority', first.current, first.attempt_ref,
            (), 'possibly_dispatched', 'unknown', 'policy/1', 'approved-retry-fixture',
            'retry', request.operation_ref, request.payload_digest,
        )
        permitted = registry.reconcile(replace(
            request, command='reconcile', request_ref='reconcile/1', idempotency='reconcile/1',
            expected_current=first.current, attempt_ref=first.attempt_ref, reconciliation=reconciliation,
        ))
        self.assertTrue(permitted.reconciliation_created and permitted.retry_permitted)
        return replace(request, request_ref='begin/2', idempotency='begin/2',
                       expected_current=permitted.current)

    def test_reconciled_retry_rechecks_applicability_and_preserves_historical_replay(self):
        registry, request = self.prepare()
        first = registry.begin(request, **self.proved(request))
        self.assertTrue(first.attempt_created)
        retry = self.reconciled_retry(registry, request, first)
        before = registry.knowledge(), self.local.snapshot()
        original = self.arguments['observed']
        unknown = replace(original.handling_applicability, outcome='unresolved', handling=None)
        observation = replace(original, handling_applicability=unknown)

        historical = registry.begin(request, expected_observation=observation, observed=observation)
        self.assertEqual(historical.attempt_ref, first.attempt_ref)
        self.assertFalse(historical.attempt_created)
        rejected = registry.begin(retry, expected_observation=observation, observed=observation)
        self.assertEqual(rejected.reason, 'oad-handling-applicability')
        self.assertFalse(rejected.attempt_created)
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
        first_proofs = self.proved(request)
        self.assertEqual(registry.begin(retry, **first_proofs).reason, 'dispatch-source-proof-unverified')
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
        self.assertTrue(registry.begin(retry, **self.proved(retry)).attempt_created)

    def test_finite_approval_history_and_watermarks_keep_the_first_consumption(self):
        issuer = self.local.fixture.fixture.fixture
        finite = issuer.inputs(request_number=4, oad_name='finite')
        source = self.fixture.original_handling()
        original = finite['expected_authorization']
        authorization = issuer.seal(replace(original, current_inputs=(*original.current_inputs, source)))
        successor = replace(finite['successor'], digest=c.successor_digest(
            finite['successor'], finite['reservation'].reservation, authorization.oad.oad,
        ))
        finite.update(expected_authorization=authorization, observed_authorization=authorization, successor=successor)
        self.store.consume(**finite)
        arguments = self.fixture.handling_inputs(authorization, source.subject)
        registry, request = self.prepare(use=arguments.pop('use'))
        before = self.local.snapshot()
        self.assertTrue(registry.begin(request, **self.proved(request, arguments)).attempt_created)
        self.assertEqual(self.local.snapshot(), before)

    def test_damaged_bp03_history_cannot_create_attempt(self):
        self.local.db.execute('DELETE FROM main.approval_publication WHERE event=?',
                              (self.local.new_issue.publication,))
        registry, request = self.prepare()
        self.assertEqual(registry.begin(request, **self.arguments).reason, 'dispatch-oad-history-unavailable')
        self.assertEqual(registry.knowledge()['attempts'], ())
        self.assertFalse(self.local.db.in_transaction)

    def test_malformed_history_payload_fails_closed_at_dispatch_preparation(self):
        db = self.local.db
        ordinal, raw = db.execute(
            'SELECT ordinal, event FROM main.approval_events ORDER BY ordinal LIMIT 1',
        ).fetchone()
        malformed = json.loads(raw)
        malformed['command']['reservation']['boundary'] = None
        invalid_events = (
            json.dumps(malformed).encode('ascii'),
            b'1' * 5_000,
            b'[' * 4_000 + b']' * 4_000,
        )
        for invalid in invalid_events:
            with self.subTest(prefix=invalid[:16]):
                db.execute('UPDATE main.approval_events SET event=? WHERE ordinal=?', (invalid, ordinal))
                registry, request = self.prepare()
                before = registry.knowledge()
                result = registry.apply(request, **self.arguments)
                self.assertEqual((result.state, result.reason),
                                 ('unresolved', 'dispatch-oad-history-unavailable'))
                self.assertEqual(registry.knowledge(), before)
                self.assertFalse(db.in_transaction)
