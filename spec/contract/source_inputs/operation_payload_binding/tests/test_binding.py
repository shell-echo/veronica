"""Synthetic original operation bytes and independent selection; no real source/use."""
import copy
import hashlib
import json
import unittest

import binding as b

BP03 = 'BP03 Authorization Authority'


def wire(value):
    # Fixtures are ASCII strings/integers only. This independent representation is
    # also used for expected hashes; no expected request comes from the OAD parser.
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf8')


def sha(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def identity(space, name, revision=None):
    value = dict(space=space, namespace_owner='fixture-content-owner', local_identity=name)
    if revision is not None:
        value['revision'] = revision
    return value


def ref(kind, name, authority='fixture-original-owner', revision='v1'):
    selected = identity(kind, name, revision)
    if kind in ('WorkOrderCapabilityGrant', 'AgentRunCapabilityGrant'):
        selected['namespace_owner'] = BP03
    return dict(type=kind, authority=authority, identity=selected,
                digest=sha(('untrusted fixture reference:' + kind + name + revision).encode()))


def payload(kind='ExecutionGrantSnapshot'):
    return dict(encoding='veronica-original-projection-read-payload-jcs-v1', operation='read',
                target=ref(kind, 'projection', BP03), purpose='read selected original projection',
                representation='native_projection_jcs', destination=ref('ReadDestination', 'destination'),
                environment=ref('ReadEnvironment', 'environment'))


def context(kind='ExecutionGrantSnapshot'):
    lineage = {key: identity(space, key) for key, space in (
        ('business_application', 'BusinessApplication'), ('client_application', 'ClientApplication'),
        ('tenant', 'Tenant'), ('principal', 'Principal'))}
    bound = lambda name, value, encoding: dict(source=ref('BoundSource', name), source_encoding=encoding,
                                               payload=wire(value).decode(), payload_digest=sha(wire(value)))
    return dict(lineage=lineage, actor=dict(kind='tenant_principal', lineage=copy.deepcopy(lineage)),
                workorder=identity('WorkOrder', 'existing-workorder'), agent_run=identity('AgentRun', 'existing-run'),
                grants=[dict(target=identity('WorkOrder', 'existing-workorder'), grant=ref('WorkOrderCapabilityGrant', 'wo-grant', BP03)),
                        dict(target=identity('AgentRun', 'existing-run'), grant=ref('AgentRunCapabilityGrant', 'run-grant', BP03))],
                handling=ref('DataHandlingDecision', 'handling', 'Data Handling Authority'),
                operation_boundary='ordinary-projection-read-boundary',
                source_cut=dict(source=ref(kind, 'projection', BP03),
                                encoding='veronica-commercial-grant-source-cut-jcs-v1' if kind=='ExecutionGrantSnapshot' else 'veronica-commercial-grant-status-source-cut-jcs-v1',
                                locator=sha(b'untrusted-original-committed-cut')),
                sources=dict(actor_source=ref('ActorAuthenticationEvidence', 'actor'),
                             capability_port=ref('CapabilityPort', 'port'), capability_profile=ref('CapabilityProfile', 'profile'),
                             lifecycle_inputs=[ref('LifecycleRevision', 'lifecycle')],
                             policy_inputs=[ref('AuthorizationPolicyRevision', 'policy')],
                             authorization_inputs=[ref('AuthorizationInput', 'auth-input')]),
                bounds=dict(time=bound('time', dict(not_before='2026-01-01T00:00:00Z', not_after='2027-01-01T00:00:00Z'), 'veronica-time-window-jcs-v1'),
                            use=bound('use', dict(maximum_uses=3), 'veronica-use-limit-jcs-v1')),
                idempotency_identity='original-operation-1',
                expected_current_predecessor=ref('OperationAuthorizationDecision', 'read-oad', BP03))


def expected_request(kind='ExecutionGrantSnapshot'):
    p = payload(kind)
    ctx = context(kind)
    # The full independent fixture expectation enumerates the normative mapping.
    return dict(operation=p['operation'], target=p['target'], purpose=p['purpose'], representation=p['representation'],
                destination=p['destination'], environment=p['environment'], lineage=ctx['lineage'], actor=ctx['actor'],
                workorder=ctx['workorder'], agent_run=ctx['agent_run'], grants=ctx['grants'], handling=ctx['handling'],
                operation_boundary=ctx['operation_boundary'], source_cut=ctx['source_cut'], sources=ctx['sources'],
                bounds=ctx['bounds'], idempotency_identity=ctx['idempotency_identity'],
                expected_current_predecessor=ctx['expected_current_predecessor'], payload_digest=sha(wire(payload(kind))))


def expected_decision(kind='ExecutionGrantSnapshot', outcome='authorized'):
    return dict(encoding='veronica-projection-read-authorization-content-jcs-v1', type='OperationAuthorizationDecision',
                authority=BP03, identity=identity('OperationAuthorizationDecision', 'read-oad', 'v2'),
                request=expected_request(kind), outcome=outcome, reason='synthetic content selection only')


def decision_ref(value):
    return dict(type='OperationAuthorizationDecision', authority=BP03, identity=copy.deepcopy(value['identity']), digest=sha(wire(value)))


def bundle(kind='ExecutionGrantSnapshot', outcome='authorized'):
    # All independent choices are fixed before mutations to submitted content.
    selected_ref = decision_ref(expected_decision(kind, outcome))
    selected = dict(encoding='veronica-projection-read-payload-selection-jcs-v1', expected_payload=payload(kind),
                    expected_request=expected_request(kind), expected_oad=copy.deepcopy(selected_ref))
    consumer = dict(encoding='veronica-projection-read-consumer-request-jcs-v1', payload=payload(kind),
                    authorization_context=context(kind), oad=copy.deepcopy(selected_ref))
    return dict(payload=payload(kind), decision=expected_decision(kind, outcome), consumer=consumer, selection=selected)


def inspect(f):
    return b.bind(wire(f['payload']), wire(f['decision']), wire(f['consumer']), selection_raw=wire(f['selection']))


def select_changed_ref(f):
    # Explicit synthetic reselection for a changed candidate, never production
    # expectation construction. Full expected payload/request stay fixed.
    new_ref = decision_ref(f['decision'])
    f['selection']['expected_oad'] = copy.deepcopy(new_ref)
    f['consumer']['oad'] = copy.deepcopy(new_ref)


class PayloadBindingTests(unittest.TestCase):
    def test_complete_two_projection_profiles_and_three_native_outcomes(self):
        for kind in ('ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot'):
            for outcome in ('authorized', 'denied', 'unresolved'):
                f = bundle(kind, outcome)
                result = inspect(f)
                self.assertTrue(result.content_matches)
                self.assertEqual(result.payload_digest, sha(wire(payload(kind))))
                self.assertEqual(result.decision_digest, sha(wire(expected_decision(kind, outcome))))
                self.assertEqual(result.native_outcome, outcome)
                self.assertEqual(result.remaining_proofs, b.UNPROVEN)
                self.assertFalse(any(k in vars(result) for k in ('authorized', 'current', 'permission', 'eligible', 'admitted', 'consume')))

    def test_each_original_business_field_cannot_reuse_selected_oad(self):
        changes = dict(operation='create', target=ref('ExecutionGrantSnapshot', 'different-target', BP03),
                       purpose='different purpose', representation='different representation',
                       destination=ref('ReadDestination', 'different-destination'), environment=ref('ReadEnvironment', 'different-environment'))
        for field, value in changes.items():
            f = bundle(); f['payload'][field] = value
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_consumer_payload_is_not_generated_from_decision(self):
        f = bundle(); f['consumer']['payload']['purpose'] = 'other consumer purpose'
        with self.assertRaises(b.Rejection): inspect(f)

    def test_consumer_authorization_context_is_independent_and_all_fields_bind(self):
        for field in ('lineage', 'actor', 'workorder', 'agent_run', 'grants', 'handling', 'operation_boundary',
                      'source_cut', 'sources', 'bounds', 'idempotency_identity', 'expected_current_predecessor'):
            f = bundle(); ctx = f['consumer']['authorization_context']
            if field == 'lineage':
                ctx['lineage']['principal']['local_identity'] = 'other-principal'; ctx['actor']['lineage'] = copy.deepcopy(ctx['lineage'])
            elif field == 'actor': ctx['actor']['kind'] = 'unsupported-actor-branch'
            elif field in ('workorder', 'agent_run'):
                ctx[field]['local_identity'] = 'other-instance'; ctx['grants'][0 if field=='workorder' else -1]['target'] = copy.deepcopy(ctx[field])
            elif field == 'grants': ctx['grants'][-1]['grant'] = ref('AgentRunCapabilityGrant', 'run-grant', BP03, 'v2')
            elif field == 'handling': ctx[field] = ref('DataHandlingDecision', 'handling', 'Data Handling Authority', 'v2')
            elif field == 'operation_boundary': ctx[field] = 'other operation boundary'
            elif field == 'source_cut': ctx[field]['locator'] = sha(b'other source cut')
            elif field == 'sources': ctx[field]['policy_inputs'] = [ref('AuthorizationPolicyRevision', 'policy', revision='v2')]
            elif field == 'bounds':
                ctx[field]['use']['payload'] = wire(dict(maximum_uses=4)).decode(); ctx[field]['use']['payload_digest'] = sha(ctx[field]['use']['payload'].encode())
            elif field == 'idempotency_identity': ctx[field] = 'different-request'
            else: ctx[field] = ref('OperationAuthorizationDecision', 'read-oad', BP03, 'v0')
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_joint_payload_digest_rewrite_still_needs_independent_full_selection(self):
        f = bundle(); f['payload']['purpose'] = 'changed complete request'
        f['consumer']['payload'] = copy.deepcopy(f['payload'])
        f['decision']['request'].update(purpose=f['payload']['purpose'], payload_digest=sha(wire(f['payload'])))
        select_changed_ref(f)
        with self.assertRaises(b.Rejection): inspect(f)

    def test_digest_is_original_bytes_not_decision_inspection_or_partial_scope(self):
        initial = bundle()
        wrong = (sha(wire(initial['decision'])), sha(wire(dict(encoding='later-inspection-query', requested=initial['consumer']['oad']))),
                 sha(wire(dict(operation='read', target=initial['payload']['target']))))
        for digest in wrong:
            f = bundle(); f['decision']['request']['payload_digest'] = digest; select_changed_ref(f)
            with self.subTest(digest=digest), self.assertRaises(b.Rejection): inspect(f)

    def test_entire_native_content_hash_not_request_hash(self):
        f = bundle(); f['decision']['reason'] = 'changed reason without reselection'
        with self.assertRaises(b.Rejection): inspect(f)

    def test_selection_native_request_is_independent_even_with_exact_reference(self):
        f = bundle(); f['selection']['expected_request']['idempotency_identity'] = 'other selected original request'
        with self.assertRaises(b.Rejection): inspect(f)

    def test_independent_selection_payload_must_also_match_its_native_request(self):
        f = bundle(); f['selection']['expected_payload']['purpose'] = 'self inconsistent selection'
        with self.assertRaises(b.Rejection): inspect(f)

    def test_context_successor_changes_do_not_change_original_payload_digest(self):
        f = bundle(); original = sha(wire(f['payload'])); predecessor = decision_ref(expected_decision())
        f['decision']['identity']['revision'] = 'v3'
        new_policy = [ref('AuthorizationPolicyRevision', 'policy', revision='v2')]
        for ctx in (f['decision']['request'], f['consumer']['authorization_context'], f['selection']['expected_request']):
            ctx['sources']['policy_inputs'] = copy.deepcopy(new_policy)
            ctx['expected_current_predecessor'] = copy.deepcopy(predecessor)
        select_changed_ref(f)
        result = inspect(f)
        self.assertEqual(result.payload_digest, original)
        self.assertTrue(result.content_matches)
        self.assertIn('current_policy_handling_grant_and_oad_proofs', result.remaining_proofs)

    def test_each_gap_stays_unselected_instead_of_being_filled_by_partner(self):
        for location in ('native', 'consumer', 'selection'):
            f = bundle()
            ctx = f['decision']['request'] if location=='native' else f['consumer']['authorization_context'] if location=='consumer' else f['selection']['expected_request']
            ctx['sources']['policy_inputs'] = {'gap': 'unestablished original policy knowledge'}
            if location == 'native': select_changed_ref(f)
            result = inspect(f)
            self.assertFalse(result.content_matches)
            self.assertTrue(any('policy_inputs' in x for x in result.declared_gaps))
            self.assertEqual(ctx['sources']['policy_inputs'], {'gap': 'unestablished original policy knowledge'})

    def test_known_conflict_is_checked_despite_unrelated_gap(self):
        f = bundle(); ctx = f['consumer']['authorization_context']
        ctx['sources']['policy_inputs'] = {'gap': 'unknown policy'}; ctx['idempotency_identity'] = 'known-conflicting-request'
        with self.assertRaises(b.Rejection): inspect(f)

    def test_unknown_original_source_cut_is_not_filled_from_other_fields(self):
        f = bundle()
        for ctx in (f['decision']['request'], f['consumer']['authorization_context'], f['selection']['expected_request']):
            ctx['source_cut'].update(encoding=None, locator=None)
        select_changed_ref(f)
        result = inspect(f)
        self.assertFalse(result.content_matches)
        self.assertTrue(any(x.endswith('.locator') for x in result.declared_gaps))

    def test_same_version_reference_fork_across_inputs_rejects(self):
        f = bundle(); f['consumer']['authorization_context']['sources']['policy_inputs'][0]['digest'] = sha(b'conflicting policy bytes')
        with self.assertRaises(b.Rejection): inspect(f)

    def test_wrong_issuer_kind_or_identity_cannot_be_native_oad(self):
        for field in ('authority', 'type', 'identity'):
            f = bundle()
            if field == 'identity': f['decision']['identity']['space'] = 'DifferentFact'
            else: f['decision'][field] = 'DifferentAuthorityOrKind'
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_wrong_reference_and_unknown_mode_do_not_infer_selection(self):
        for field in ('consumer', 'selection'):
            f = bundle(); key = 'oad' if field=='consumer' else 'expected_oad'
            f[field][key]['digest'] = sha(b'wrong selected full content')
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_requested_business_bounds_are_not_inferred_from_governing_context(self):
        f = bundle(); f['payload']['requested_bounds'] = dict(maximum_uses=3)
        with self.assertRaises(b.Rejection): inspect(f)

    def test_bound_source_encoding_tag_does_not_select_a_different_parser(self):
        f = bundle(); bad = wire(dict(maximum_uses=2)).decode()
        for ctx in (f['decision']['request'], f['consumer']['authorization_context'], f['selection']['expected_request']):
            ctx['bounds']['time'].update(payload=bad, payload_digest=sha(bad.encode()), source_encoding='veronica-use-limit-jcs-v1')
        select_changed_ref(f)
        with self.assertRaises(b.Rejection): inspect(f)

    def test_replay_content_relation_refreshes_no_authority_or_currentness(self):
        f = bundle(); first = inspect(f); second = inspect(f)
        self.assertEqual(first, second)
        for proof in ('profile_applicability_and_actual_identity_existence', 'approval_credential_and_other_predicate_requirements', 'accepted_boundary_ordering_and_atomic_use'):
            self.assertIn(proof, second.remaining_proofs)

    def test_not_required_or_permission_flags_are_not_inputs(self):
        for kind, flag in ((b.PAYLOAD, 'not_required'), (b.CONSUMER, 'permission'), (b.SELECTION, 'current')):
            f = bundle(); value = f['payload'] if kind==b.PAYLOAD else f['consumer'] if kind==b.CONSUMER else f['selection']
            value[flag] = True
            with self.subTest(kind=kind), self.assertRaises(b.Rejection): b.encode(kind, value)

    def test_explicit_create_spawn_or_future_instance_misbinding_cannot_hide(self):
        for change in ('create', 'spawn', 'future-instance'):
            f = bundle()
            if change in ('create', 'spawn'): f['payload']['operation'] = change
            else:
                f['consumer']['authorization_context']['agent_run']['local_identity'] = 'future-child'
                f['consumer']['authorization_context']['grants'][-1]['target']['local_identity'] = 'future-child'
            with self.subTest(change=change), self.assertRaises(b.Rejection): inspect(f)

    def test_canonical_closed_shapes_and_unicode(self):
        f = bundle(); good = wire(f['payload'])
        for bad in (b' '+good, good+b'\n', good[:-1]+b',"purpose":"duplicate"}', b'\xff', b'{"encoding":NaN}'):
            with self.subTest(raw=bad[:30]), self.assertRaises(b.Rejection): b.decode(b.PAYLOAD, bad)
        value = payload(); value['purpose'] = 'e\u0301'
        with self.assertRaises(b.Rejection): b.encode(b.PAYLOAD, value)
        value = payload(); del value['target']
        with self.assertRaises(b.Rejection): b.encode(b.PAYLOAD, value)

    def test_text_and_frame_resource_boundaries(self):
        value = payload(); value['purpose'] = 'p'*256
        self.assertEqual(b.decode(b.PAYLOAD, b.encode(b.PAYLOAD, value)), value)
        value['purpose'] += 'p'
        with self.assertRaises(b.Rejection): b.encode(b.PAYLOAD, value)
        f = bundle()
        for index in range(4):
            raws = [wire(f['payload']), wire(f['decision']), wire(f['consumer']), wire(f['selection'])]
            raws[index] = b'x'*65537
            with self.subTest(index=index), self.assertRaises(b.Rejection): b.bind(*raws[:3], selection_raw=raws[3])
        with self.assertRaises(b.Rejection): b.bind(wire(f['payload']), None, wire(f['consumer']), selection_raw=wire(f['selection']))

    def test_no_input_or_request_cache_can_supply_previous_knowledge(self):
        first = bundle(); self.assertTrue(inspect(first).content_matches)
        second = bundle(); second['selection']['expected_request']['payload_digest'] = {'gap': 'unselected original bytes digest'}
        result = inspect(second)
        self.assertFalse(result.content_matches)
        self.assertTrue(any(x.endswith('payload_digest') for x in result.declared_gaps))
