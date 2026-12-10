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
    from dispatch_preparation import LocalOADRegistry, source_proof_message, source_read_requests
    from dispatch_source_access import (
        ADMISSION_ROLES, DISCLOSURE, READER, AdmissionProofs, ReadAdmission, ReadScope, SourceResponse,
        admission_proof_message, decision_digest, observation_digest,
    )
    from dispatch_trust import TRUST_BINDING, TRUST_CHECKPOINT, VERIFICATION_MATERIAL, TrustBinding, TrustCut
finally:
    sys.path.pop(0)


def reference(value):
    return json.dumps(asdict(value), sort_keys=True, separators=(',', ':'))


class DispatchPreparationTests(unittest.TestCase):
    keys = {'BP03 Authorization Authority': b'fixture-policy-key',
            'Data Handling Authority': b'fixture-handling-key'}
    admission_keys = {'Lineage Authority': b'fixture-reader-admission-key',
                      'Data Handling Authority': b'fixture-handling-admission-key',
                      'BP03 Authorization Authority': b'fixture-oad-admission-key'}
    read_scope = ReadScope(ref(READER, 'Lineage Authority', 'dispatch-reader'), 'dispatch-evidence',
                           'source-proof', 'dispatch-preparation',
                           ref('environment', 'Fixture Environment Owner', 'evaluation'))

    def setUp(self):
        self.fixture = fixtures.ConsumerTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.local = self.fixture.fixture
        self.store = self.fixture.store
        _, self.arguments = self.fixture.issue_with_handling()
        self.use = self.arguments.pop('use')
        self.responses = {}

    def read_source(self, request, disclosure, checkpoint):
        return self.responses.get((request, disclosure, checkpoint))

    @staticmethod
    def trust_bindings(use):
        return tuple(TrustBinding(
            ref(TRUST_BINDING, 'BP03 Authorization Authority', 'trust-' + label),
            ref(VERIFICATION_MATERIAL, owner, 'key-' + label),
            use.boundary, 1, 10,
        ) for label, owner in (('policy', 'BP03 Authorization Authority'), ('handling', 'Data Handling Authority')))

    @classmethod
    def admission_bindings(cls, use):
        return tuple(TrustBinding(
            ref(TRUST_BINDING, 'BP03 Authorization Authority', 'admission-trust-' + owner),
            ref(VERIFICATION_MATERIAL, owner, 'admission-key-' + owner),
            use.boundary, 1, 10,
        ) for owner in cls.admission_keys)

    @staticmethod
    def read_trust(binding, now):
        return TrustCut(binding, ref(TRUST_CHECKPOINT, 'BP03 Authorization Authority',
                                    binding.reference.identity.local_identity), now, 'current')

    @staticmethod
    def read_admission(request, now):
        source = request.target.issuer
        label = 'policy' if source == 'BP03 Authorization Authority' else 'handling'

        def current(kind, owner, name, predecessor, outcome):
            name += '-' + request.dispatch_digest.removeprefix('sha256:')
            subject = ref(kind, owner, name)
            subject = replace(subject, digest=decision_digest(request, subject, predecessor, outcome))
            observed = c.CurrentInput(subject, ref(c.CURRENT_INPUT, owner, name + '-at-read'), 'current')
            return replace(observed, observation=replace(observed.observation, digest=observation_digest(observed, now)))

        reader = request.scope.reader
        authenticated_reader = c.CurrentInput(reader, ref(c.CURRENT_INPUT, reader.issuer, 'reader-at-read'), 'current')
        handling = current('DataHandlingDecision', 'Data Handling Authority', 'read-handling-' + label,
                           authenticated_reader.observation, 'allowed')
        authorization = current('OperationAuthorizationDecision', 'BP03 Authorization Authority',
                                'read-oad-' + label, handling.subject, 'authorized')
        disclosure = current(DISCLOSURE, source, 'disclosure-' + label, authorization.subject, 'allowed')
        return ReadAdmission(request, authenticated_reader, handling, authorization, disclosure,
                             handling.subject, authorization.subject, now, 'allowed', 'authorized', 'allowed')

    def prepare(self, *, use=None, verify_source=True, read_trust=True, source_trust=True,
                read_admission=True, read_scope=True, admission_trust=True, verify_admission=True,
                read_source=True, **changes):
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
        verify_observation = self.verify_source if verify_source is True else verify_source
        verify_read = self.verify_source if verify_admission is True else verify_admission

        def verify(owner, material, message, proof):
            if json.loads(message)['profile'] == 'r36-dispatch-read-attestation-fixture-v1':
                return verify_read(owner, material, message, proof)
            return verify_observation(owner, material, message, proof)

        read = self.read_trust if read_trust is True else read_trust
        trust = self.trust_bindings(use) if source_trust is True else source_trust
        read_trust_selection = self.admission_bindings(use) if admission_trust is True else admission_trust
        scope = self.read_scope if read_scope is True else read_scope
        admission = self.read_admission if read_admission is True else read_admission
        registry = LocalOADRegistry(inputs, store=self.store, selected_use=use, source_trust=trust,
                                    read_trust=read, read_scope=scope, read_admission=admission,
                                    admission_trust=read_trust_selection,
                                    read_source=self.read_source if read_source is True else read_source,
                                    verify_source=verify if verify_observation is not None else None)
        request = Request(**selected, command='begin', request_ref='begin/1', idempotency='begin/1',
                          expected_current=None, now=1)
        return registry, request

    @classmethod
    def verify_source(cls, owner, material, message, proof):
        if material == ref(VERIFICATION_MATERIAL, owner, 'admission-key-' + owner):
            return hmac.compare_digest(hmac.digest(cls.admission_keys[owner], message, 'sha256'), proof)
        label = 'policy' if owner == 'BP03 Authorization Authority' else 'handling'
        if material != ref(VERIFICATION_MATERIAL, owner, 'key-' + label):
            return False
        return hmac.compare_digest(hmac.digest(cls.keys[owner], message, 'sha256'), proof)

    def proved(self, request, arguments=None, *, cuts=None, admissions=None, admission_cuts=None, source_tags=None):
        if arguments is None:
            arguments = self.arguments
        observation = arguments['observed']
        if cuts is None:
            cuts = tuple(self.read_trust(binding, request.now) for binding in self.trust_bindings(observation.use))
        if admissions is None:
            reads = source_read_requests(request, observation, self.read_scope)
            admissions = tuple(self.read_admission(read, request.now) for read in reads)
        if admission_cuts is None:
            admission_cuts = tuple(self.read_trust(binding, request.now)
                                   for binding in self.admission_bindings(observation.use))
        read_proofs = []
        for admission, owner, source_cut in zip(admissions, self.keys, cuts):
            tags = [hmac.digest(key, admission_proof_message(admission, role, cut), 'sha256')
                    for role, cut, key in zip(ADMISSION_ROLES, (*admission_cuts, source_cut),
                                              (*self.admission_keys.values(), self.keys[owner]))]
            read_proofs.append(AdmissionProofs(*tags))
        responses = []
        for role, key, admission, cut in zip(('applicability', 'handling'), self.keys.values(), admissions, cuts):
            payload = source_proof_message(request, observation, role, cut, admission)
            proof = hmac.digest(key, payload, 'sha256') if source_tags is None else source_tags[len(responses)]
            slot = admission.request, admission.disclosure.subject, cut.checkpoint
            self.responses[slot] = SourceResponse(*slot, payload, proof)
            responses.append(self.responses[slot])
        self.last_responses = tuple(responses)
        return arguments | {'admission_proofs': tuple(read_proofs)}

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
        alter = lambda response: response

        def read(request, disclosure, checkpoint):
            return alter(self.read_source(request, disclosure, checkpoint))

        registry, request = self.prepare(read_source=read)
        valid = self.proved(request)
        policy, handling = self.last_responses
        before = registry.knowledge(), self.local.snapshot()

        for alter, reason in (
            (lambda _: None, 'dispatch-source-proof-unavailable'),
            (lambda response: replace(response, proof=b''), 'dispatch-source-response-mismatch'),
            (lambda response: replace(response, proof=b'wrong') if response == policy else response,
             'dispatch-source-proof-unverified'),
            (lambda response: replace(response, proof=b'wrong') if response == handling else response,
             'dispatch-source-proof-unverified'),
            (lambda response: replace(response, proof=handling.proof) if response == policy else response,
             'dispatch-source-proof-unverified'),
        ):
            with self.subTest(reason=reason, alter=alter):
                result = registry.begin(request, **valid)
                self.assertEqual(result.reason, reason)
                self.assertFalse(result.attempt_created)
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

        unavailable, _ = self.prepare(verify_source=None)
        self.assertEqual(unavailable.begin(request, **valid).reason, 'dispatch-source-proof-unavailable')
        alter = lambda response: response
        self.assertTrue(registry.begin(request, **valid).attempt_created)

    def test_source_proofs_need_both_independent_current_trust_cuts(self):
        selected = self.trust_bindings(self.use)
        for role, binding in enumerate(selected):
            def read(binding_to_read, now):
                cut = self.read_trust(binding_to_read, now)
                return alteration(cut) if binding_to_read == binding else cut

            for alteration in (
                lambda cut: None,
                lambda cut: replace(cut, disposition='revoked'),
                lambda cut: replace(cut, observed_at=cut.observed_at - 1),
                lambda cut: replace(cut, binding=replace(cut.binding, material=replace(
                    cut.binding.material, revision='rotated'))),
            ):
                with self.subTest(role=role, alteration=alteration):
                    registry, request = self.prepare(read_trust=read)
                    before = registry.knowledge(), self.local.snapshot()
                    result = registry.begin(request, **self.proved(request))
                    self.assertEqual(result.reason, 'dispatch-source-trust-unavailable')
                    self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

        registry, request = self.prepare(source_trust=tuple(reversed(selected)))
        self.assertEqual(registry.begin(request, **self.proved(request)).reason,
                         'dispatch-source-trust-unavailable')
        registry, request = self.prepare()
        expired = replace(request, now=10)
        self.assertEqual(registry.begin(expired, **self.proved(expired)).reason,
                         'dispatch-source-trust-unavailable')
        self.assertTrue(registry.begin(request, **self.proved(request)).attempt_created)

    def test_current_trust_cut_is_part_of_the_proof_and_rechecked_after_verification(self):
        selected = self.trust_bindings(self.use)
        for affected in selected:
            with self.subTest(affected=affected):
                rotate = False
                rotate_during_verification = False

                def read(binding, now):
                    cut = self.read_trust(binding, now)
                    if rotate and binding == affected:
                        return replace(cut, checkpoint=replace(cut.checkpoint, revision='later'))
                    return cut

                def verify(owner, material, message, proof):
                    nonlocal rotate
                    verified = self.verify_source(owner, material, message, proof)
                    if rotate_during_verification and owner == 'Data Handling Authority':
                        rotate = True
                    return verified

                registry, request = self.prepare(read_trust=read, verify_source=verify)
                original = self.proved(request)
                old_tags = tuple(response.proof for response in self.last_responses)
                before = registry.knowledge(), self.local.snapshot()
                rotate_during_verification = True
                self.assertEqual(registry.begin(request, **original).reason, 'dispatch-source-trust-changed')
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

                rotate_during_verification = False
                self.assertEqual(registry.begin(request, **original).reason, 'dispatch-read-proof-unverified')
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
                current_cuts = tuple(read(binding, request.now) for binding in selected)
                stale_source = self.proved(request, cuts=current_cuts, source_tags=old_tags)
                self.assertEqual(registry.begin(request, **stale_source).reason,
                                 'dispatch-source-proof-unverified')
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
                self.assertTrue(registry.begin(request, **self.proved(request, cuts=current_cuts)).attempt_created)

    def test_trust_reread_requires_a_typed_validity_interval(self):
        calls = 0

        def read(binding, now):
            nonlocal calls
            if binding.reference.identity.local_identity.startswith('trust-'):
                calls += 1
            cut = self.read_trust(binding, now)
            if calls == 4:
                return replace(cut, binding=replace(binding, valid_from=True))
            return cut

        registry, request = self.prepare(read_trust=read)
        before = registry.knowledge(), self.local.snapshot()

        result = registry.begin(request, **self.proved(request))

        self.assertEqual(result.reason, 'dispatch-source-trust-changed')
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
        self.assertTrue(registry.begin(request, **self.proved(request)).attempt_created)

    def test_both_exact_read_admissions_precede_any_proof_verification(self):
        verification_calls = []

        def verify(*values):
            verification_calls.append(values[0])
            return self.verify_source(*values)

        alterations = (
            lambda admission: None,
            lambda admission: replace(admission, handling_outcome='denied'),
            lambda admission: replace(admission, authorization_outcome='unresolved'),
            lambda admission: replace(admission, disclosure_outcome='denied'),
            lambda admission: replace(admission, reader=replace(admission.reader, disposition='revoked')),
            lambda admission: replace(admission, observed_at=0),
            lambda admission: replace(admission, request=replace(
                admission.request, scope=replace(admission.request.scope, destination='other-destination'),
            )),
            lambda admission: replace(admission, authorized_handling=replace(
                admission.authorized_handling, revision='other',
            )),
            lambda admission: replace(admission, disclosed_authorization=self.use.oad),
        )
        for source in self.keys:
            for alter in alterations:
                with self.subTest(source=source, alter=alter):
                    def read(request, now):
                        admitted = self.read_admission(request, now)
                        return alter(admitted) if request.target.issuer == source else admitted

                    registry, request = self.prepare(read_admission=read, verify_source=verify)
                    before = registry.knowledge(), self.local.snapshot()
                    result = registry.begin(request, **self.proved(request))
                    self.assertEqual(result.reason, 'dispatch-source-read-unavailable')
                    self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
                    self.assertEqual(verification_calls, [])

    def test_each_read_authority_must_attest_before_source_verification(self):
        source_calls = []
        reads = []

        def verify_observation(*values):
            source_calls.append(values[0])
            return self.verify_source(*values)

        def read(request, disclosure, checkpoint):
            reads.append(request.target.issuer)
            return self.read_source(request, disclosure, checkpoint)

        registry, request = self.prepare(verify_source=verify_observation, read_source=read)
        valid = self.proved(request)
        proofs = valid['admission_proofs']
        before = registry.knowledge(), self.local.snapshot()
        for index, bundle in enumerate(proofs):
            other_bundle = proofs[1 - index]
            for role in ADMISSION_ROLES:
                for tag, reason in ((b'', 'dispatch-read-proof-unavailable'),
                                    (getattr(other_bundle, role), 'dispatch-read-proof-unverified')):
                    with self.subTest(index=index, role=role, reason=reason):
                        admissions = list(proofs)
                        admissions[index] = replace(bundle, **{role: tag})
                        result = registry.begin(request, **(valid | {'admission_proofs': tuple(admissions)}))
                        self.assertEqual(result.reason, reason)
                        self.assertFalse(result.attempt_created)
                        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
                        self.assertEqual(source_calls, [])
                        self.assertEqual(reads, [])

        self.assertTrue(registry.begin(request, **valid).attempt_created)
        self.assertEqual(source_calls, list(self.keys))
        self.assertEqual(reads, list(self.keys))

    def test_source_response_must_match_its_read_and_exact_bytes(self):
        alter = lambda response: response

        def read(request, disclosure, checkpoint):
            response = self.read_source(request, disclosure, checkpoint)
            return response if request.target.issuer == 'BP03 Authorization Authority' else alter(response)

        registry, request = self.prepare(read_source=read)
        arguments = self.proved(request)
        policy, _ = self.last_responses
        before = registry.knowledge(), self.local.snapshot()
        for alter in (
            lambda response: replace(response, request=policy.request),
            lambda response: replace(response, disclosure=policy.disclosure),
            lambda response: replace(response, trust_checkpoint=replace(response.trust_checkpoint, revision='other')),
            lambda response: replace(response, payload=response.payload + b' '),
        ):
            with self.subTest(alter=alter):
                result = registry.begin(request, **arguments)
                self.assertEqual(result.reason, 'dispatch-source-response-mismatch')
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

        alter = lambda response: response
        self.assertTrue(registry.begin(request, **arguments).attempt_created)

    def test_disclosure_drift_between_reads_stops_the_second_source(self):
        reads = []
        revoke = True

        def read_admission(request, now):
            admission = self.read_admission(request, now)
            if reads and revoke and request.target.issuer == 'Data Handling Authority':
                return replace(admission, disclosure_outcome='denied')
            return admission

        def read_source(request, disclosure, checkpoint):
            reads.append(request.target.issuer)
            return self.read_source(request, disclosure, checkpoint)

        registry, request = self.prepare(read_admission=read_admission, read_source=read_source)
        arguments = self.proved(request)
        before = registry.knowledge(), self.local.snapshot()
        self.assertEqual(registry.begin(request, **arguments).reason, 'dispatch-source-read-changed')
        self.assertEqual(reads, ['BP03 Authorization Authority'])
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

        revoke = False
        reads.clear()
        accepted = registry.begin(request, **arguments)
        self.assertTrue(accepted.attempt_created)
        self.assertEqual(reads, list(self.keys))
        reads.clear()
        replay = registry.begin(request)
        self.assertEqual(replay.attempt_ref, accepted.attempt_ref)
        self.assertFalse(replay.attempt_created)
        self.assertEqual(reads, [])

    def test_read_attestation_requires_independent_current_trust_on_both_reads(self):
        selected = self.admission_bindings(self.use)
        for binding in selected:
            with self.subTest(owner=binding.material.issuer):
                changed = False

                def read(lookup, now):
                    cut = self.read_trust(lookup, now)
                    return replace(cut, disposition='revoked') if lookup == binding and changed else cut

                def verify_read(owner, material, message, proof):
                    nonlocal changed
                    verified = self.verify_source(owner, material, message, proof)
                    if material == binding.material:
                        changed = True
                    return verified

                registry, request = self.prepare(read_trust=read, verify_admission=verify_read)
                valid = self.proved(request)
                before = registry.knowledge(), self.local.snapshot()
                self.assertEqual(registry.begin(request, **valid).reason, 'dispatch-read-trust-changed')
                self.assertEqual(registry.begin(request, **valid).reason, 'dispatch-read-trust-unavailable')
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

    def test_read_admission_cannot_reuse_operation_or_other_read_decisions(self):
        observed = self.arguments['observed']
        reused = []

        def read(request, now):
            admitted = self.read_admission(request, now)
            if request.target.issuer == 'BP03 Authorization Authority':
                reused.append(admitted)
                return admitted
            return replace(admitted, handling=reused[0].handling,
                           authorized_handling=reused[0].handling.subject)

        registry, request = self.prepare(read_admission=read)
        self.assertEqual(registry.begin(request, **self.proved(request)).reason,
                         'dispatch-source-read-unavailable')

        def use_operation_decisions(request, now):
            admitted = self.read_admission(request, now)
            return replace(admitted, handling=observed.handling.current,
                           authorized_handling=observed.handling.current.subject,
                           authorization=replace(admitted.authorization, subject=self.use.oad),
                           disclosed_authorization=self.use.oad)

        registry, request = self.prepare(read_admission=use_operation_decisions)
        self.assertEqual(registry.begin(request, **self.proved(request)).reason,
                         'dispatch-source-read-unavailable')
        self.assertEqual(registry.knowledge()['attempts'], ())

    def test_read_decisions_each_cover_the_exact_read_request(self):
        other_scope = replace(self.read_scope, destination='other-destination')
        observed = self.arguments['observed']
        for role in range(2):
            with self.subTest(role=role):
                def read(request, now):
                    index = 0 if request.target.issuer == 'BP03 Authorization Authority' else 1
                    if index != role:
                        return self.read_admission(request, now)
                    old = self.read_admission(replace(request, scope=other_scope), now)
                    return replace(old, request=request)

                registry, request = self.prepare(read_admission=read)
                reads = source_read_requests(request, observed, self.read_scope)
                rebound = tuple(read(item, request.now) for item in reads)
                before = registry.knowledge(), self.local.snapshot()
                result = registry.begin(request, **self.proved(request, admissions=rebound))
                self.assertEqual(result.reason, 'dispatch-source-read-unavailable')
                self.assertEqual((registry.knowledge(), self.local.snapshot()), before)

    def test_read_disclosure_revision_is_bound_and_reread_before_attempt(self):
        change = False
        during_verification = True

        def read(request, now):
            admission = self.read_admission(request, now)
            if not change or request.target.issuer == 'Data Handling Authority':
                return admission
            disclosure = admission.disclosure
            updated = replace(disclosure, observation=replace(disclosure.observation, revision='later'))
            updated = replace(updated, observation=replace(updated.observation, digest=observation_digest(updated, now)))
            return replace(admission, disclosure=updated)

        def verify(owner, material, message, proof):
            nonlocal change
            verified = self.verify_source(owner, material, message, proof)
            if during_verification and owner == 'Data Handling Authority':
                change = True
            return verified

        registry, request = self.prepare(read_admission=read, verify_source=verify)
        valid = self.proved(request)
        old_tags = tuple(response.proof for response in self.last_responses)
        before = registry.knowledge(), self.local.snapshot()
        self.assertEqual(registry.begin(request, **valid).reason, 'dispatch-source-read-changed')
        during_verification = False
        self.assertEqual(registry.begin(request, **valid).reason, 'dispatch-read-proof-unverified')
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
        reads = source_read_requests(request, self.arguments['observed'], self.read_scope)
        admitted = tuple(read(item, request.now) for item in reads)
        stale_source = self.proved(request, admissions=admitted, source_tags=old_tags)
        self.assertEqual(registry.begin(request, **stale_source).reason,
                         'dispatch-source-proof-unverified')
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
        self.assertTrue(registry.begin(request, **self.proved(request, admissions=admitted)).attempt_created)

    def test_matching_handling_observations_cannot_reuse_proof_after_ref_drift(self):
        registry, request = self.prepare()
        valid = self.proved(request)
        old_tags = tuple(response.proof for response in self.last_responses)
        old = valid['observed']
        current = old.handling.current
        changed = replace(current, observation=replace(current.observation, revision='different-observation'))
        drifted = replace(old, current=tuple(changed if item == current else item for item in old.current),
                          handling=replace(old.handling, current=changed))
        before = registry.knowledge(), self.local.snapshot()

        result = registry.begin(request, **(valid | {'expected_observation': drifted, 'observed': drifted}))

        self.assertEqual(result.reason, 'dispatch-read-proof-unverified')
        self.assertFalse(result.attempt_created)
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
        stale_source = self.proved(request, {'expected_observation': drifted, 'observed': drifted}, source_tags=old_tags)
        self.assertEqual(registry.begin(request, **stale_source).reason,
                         'dispatch-source-proof-unverified')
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

        def verify(owner, material, message, proof):
            nonlocal verify_nested
            if owner == 'BP03 Authorization Authority' and verify_nested:
                verify_nested = False
                nested = replace(request, request_ref='begin/nested', idempotency='begin/nested')
                nested_results.append(registry.begin(nested, **self.proved(nested)))
            return self.verify_source(owner, material, message, proof)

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

        def verify(owner, material, message, proof):
            verified = self.verify_source(owner, material, message, proof)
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
        old_tags = tuple(response.proof for response in self.last_responses)
        self.assertEqual(registry.begin(retry, **first_proofs).reason, 'dispatch-read-proof-unverified')
        self.assertEqual((registry.knowledge(), self.local.snapshot()), before)
        stale_source = self.proved(retry, source_tags=old_tags)
        self.assertEqual(registry.begin(retry, **stale_source).reason,
                         'dispatch-source-proof-unverified')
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

    def test_sqlite_errors_in_trust_admission_and_source_callbacks_fail_closed(self):
        import sqlite3

        def fail(*_args, **_kwargs):
            raise sqlite3.OperationalError('database is locked')

        for field, expected_reason in (
            ('read_trust', 'dispatch-source-trust-unavailable'),
            ('read_admission', 'dispatch-source-read-unavailable'),
            ('read_source', 'dispatch-source-proof-unavailable'),
            ('verify_source', 'dispatch-read-proof-unavailable'),
        ):
            with self.subTest(callback=field):
                registry, request = self.prepare()
                arguments = self.proved(request)
                setattr(registry, '_' + field, fail)
                before = registry.knowledge()
                result = registry.apply(request, **arguments)
                self.assertEqual((result.state, result.reason), ('unresolved', expected_reason))
                self.assertEqual(registry.knowledge(), before)
