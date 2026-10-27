"""Immutable candidate bytes and declared graph bindings, not actual Grant authority."""
import copy
import unittest
import grant_read as c
from fixtures import AUTH, assess, bound, content_bundle, grant, recut, reply, source, unknown


def read(q, r, raws):
    return c.assess(c.encode(q, 'GrantReadQuery'), c.encode(r, 'GrantReadCandidate'), source_contents=raws)


def replace_last(q, bodies, raws, value):
    recut(value)
    raw = c.encode(value, 'GrantContent')
    q = copy.deepcopy(q)
    q['requested']['grant'] = c.content_ref(raw)
    return q, reply(q), [*raws[:-1], raw]


def execution_source(target, revision='future'):
    return dict(type=target['space'], authority='BP01 Execution Authority',
                identity=dict(copy.deepcopy(target), revision=revision), digest=c.digest(b'fixture-execution-source'))


def set_source(value, position, ref):
    if position == 'bound':
        value['bounds']['capability']['source'] = ref
    elif position in ('authorization_inputs', 'lineage_inputs'):
        value['sources'][position] = [ref]
    else:
        value['sources'][position] = ref
    recut(value)


class GrantContentTests(unittest.TestCase):
    def test_complete_wo_root_child_and_deep_candidate_bytes_are_still_unverified(self):
        for kind in ('workorder', 'root', 'child', 'grandchild'):
            q, r, bodies, raws = content_bundle(kind)
            out = read(q, r, raws)
            self.assertEqual((out.wire_outcome, out.reason),
                             ('unresolved', 'grant-source-authentication-currentness-unproven'))
            self.assertEqual(out.remaining_proofs, c.UNPROVEN)
            self.assertEqual(out.assurance, 'unverified_source_candidate')
            for body, raw in zip(bodies, raws):
                self.assertEqual(c.decode(raw, 'GrantContent'), body)
                self.assertNotIn('digest', body)
                self.assertNotIn('current', body)
                self.assertNotEqual(body['payload_digest'], c.content_ref(raw)['digest'])

    def test_matching_refs_and_heads_without_native_bytes_are_no_longer_complete(self):
        q, r, _, raws = content_bundle()
        for provided in ((), raws[:-1], raws[1:]):
            self.assertEqual(read(q, r, provided).reason, 'missing-grant-content')

    def test_every_top_level_native_field_is_required(self):
        _, _, bodies, _ = content_bundle()
        for name in bodies[-1]:
            value = copy.deepcopy(bodies[-1])
            del value[name]
            with self.subTest(field=name), self.assertRaises(c.Rejection):
                c.encode(value, 'GrantContent')

    def test_each_source_and_bound_dimension_is_explicit_or_gap(self):
        _, _, bodies, _ = content_bundle()
        for group in ('sources', 'bounds'):
            for name in bodies[-1][group]:
                value = copy.deepcopy(bodies[-1])
                del value[group][name]
                with self.subTest(group=group, field=name), self.assertRaises(c.Rejection):
                    c.encode(value, 'GrantContent')
        value = copy.deepcopy(bodies[-1])
        for name in value['bounds']:
            value['bounds'][name] = dict(gap='required semantic bound not established')
        recut(value)
        self.assertEqual(c.decode(c.encode(value, 'GrantContent'), 'GrantContent'), value)

    def test_content_ref_locks_every_immutable_field_not_only_header(self):
        q, r, bodies, raws = content_bundle()
        for field in ('purpose', 'operation_boundary', 'payload_digest', 'idempotency_identity'):
            value = copy.deepcopy(bodies[-1])
            value[field] = c.digest(b'other') if field == 'payload_digest' else 'changed'
            raw = c.encode(value, 'GrantContent')
            self.assertNotEqual(c.content_ref(raw), q['requested']['grant'])
            with self.subTest(field=field), self.assertRaisesRegex(c.Rejection, 'content-reference-binding'):
                read(q, r, [*raws[:-1], raw])

    def test_exact_ref_kind_namespace_identity_revision_digest_bind_native_bytes(self):
        q, _, _, raws = content_bundle()
        for field in ('identity', 'revision', 'digest'):
            changed = copy.deepcopy(q)
            ref = changed['requested']['grant']
            if field == 'identity':
                ref['identity']['local_identity'] = 'another-logical-grant'
            elif field == 'revision':
                ref['identity']['revision'] = '2'
            else:
                ref['digest'] = 'sha256:' + '0' * 64
            with self.subTest(field=field), self.assertRaisesRegex(c.Rejection, 'content-reference-binding'):
                read(changed, reply(changed), raws)

    def test_wrong_native_owner_type_or_namespace_is_not_a_source(self):
        _, _, bodies, _ = content_bundle()
        for field in ('authority', 'namespace', 'type'):
            value = copy.deepcopy(bodies[-1])
            if field == 'namespace':
                value['identity']['namespace_owner'] = 'BP01 Execution Authority'
            elif field == 'type':
                value['type'] = 'CredentialGrant'
            else:
                value[field] = 'caller'
            with self.subTest(field=field), self.assertRaises(c.Rejection):
                c.encode(value, 'GrantContent')

    def test_native_target_key_actor_and_relation_are_not_inferred_from_ref_label(self):
        _, _, bodies, _ = content_bundle()
        for fault in ('key', 'actor', 'parent', 'root', 'relation'):
            value = copy.deepcopy(bodies[-1])
            if fault == 'key':
                value['key']['workorder']['local_identity'] = 'other'
            elif fault == 'actor':
                value['actor']['lineage']['principal']['local_identity'] = 'other'
            elif fault == 'parent':
                value['direct_parent']['local_identity'] = 'other'
            elif fault == 'root':
                value['root']['local_identity'] = 'other'
            else:
                value['relationship'] = 'root_run'
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                c.encode(value, 'GrantContent')

    def test_self_consistent_wrong_query_target_or_key_still_conflicts_with_content(self):
        q, _, _, raws = content_bundle()
        changed = copy.deepcopy(q)
        changed['requested']['target']['local_identity'] = 'other-run'
        with self.assertRaisesRegex(c.Rejection, 'content-target-key-binding'):
            read(changed, reply(changed), raws)
        changed = copy.deepcopy(q)
        for lineage in (changed['key']['lineage'], changed['context']['reader']['lineage']):
            lineage['tenant']['local_identity'] = 'another-tenant'
        with self.assertRaisesRegex(c.Rejection, 'content-target-key-binding'):
            read(changed, reply(changed), raws)

    def test_jointly_omitted_declared_parent_in_query_and_response_is_rejected(self):
        q, _, _, raws = content_bundle('child')
        q['expected_ancestors'].pop()
        with self.assertRaisesRegex(c.Rejection, 'content-reference-binding|content-ancestor-binding'):
            read(q, reply(q), [raws[0], raws[-1]])

    def test_native_ancestor_prefix_rejects_extra_wrong_or_reordered_declared_ancestors(self):
        q, _, _, raws = content_bundle('grandchild')
        q['expected_ancestors'][1:3] = reversed(q['expected_ancestors'][1:3])
        with self.assertRaisesRegex(c.Rejection, 'content-ancestor-binding'):
            read(q, reply(q), raws)
        q, _, _, raws = content_bundle('child')
        q['expected_ancestors'][1]['grant']['digest'] = 'sha256:' + '1' * 64
        with self.assertRaises(c.Rejection):
            read(q, reply(q), raws)

    def test_workorder_root_declaration_and_run_content_must_agree(self):
        q, _, bodies, raws = content_bundle('root')
        wo = copy.deepcopy(bodies[0])
        wo['root']['local_identity'] = 'different-planned-root'
        wo_raw = c.encode(wo, 'GrantContent')
        q['expected_ancestors'][0]['grant'] = c.content_ref(wo_raw)
        run = copy.deepcopy(bodies[-1])
        run['ancestors'] = copy.deepcopy(q['expected_ancestors'])
        recut(run)
        run_raw = c.encode(run, 'GrantContent')
        q['requested']['grant'] = c.content_ref(run_raw)
        with self.assertRaisesRegex(c.Rejection, 'content-root-binding'):
            read(q, reply(q), [wo_raw, run_raw])

    def test_extra_duplicate_or_unbound_content_is_not_ignored(self):
        q, r, _, raws = content_bundle()
        with self.assertRaisesRegex(c.Rejection, 'duplicate-grant-content'):
            read(q, r, [*raws, raws[-1]])
        _, _, _, foreign = content_bundle(client='b')
        with self.assertRaisesRegex(c.Rejection, 'content-reference-binding'):
            read(q, r, [*raws, foreign[0]])

    def test_content_set_order_has_no_parent_authority_of_its_own(self):
        q, r, _, raws = content_bundle('grandchild')
        self.assertEqual(read(q, r, list(reversed(raws))).wire_outcome, 'unresolved')
        # Raw transport order is not topology; exact content prefixes determine it.

    def test_source_cut_closure_cannot_jointly_omit_a_declared_original_reference(self):
        _, _, bodies, _ = content_bundle('workorder')
        value = copy.deepcopy(bodies[0])
        self.assertTrue(value['source_cuts'])
        value['source_cuts'].pop()
        with self.assertRaisesRegex(c.Rejection, 'content-source-cut-closure'):
            c.encode(value, 'GrantContent')

    def test_source_cuts_reject_duplicates_extra_rebinding_and_half_null(self):
        _, _, bodies, _ = content_bundle()
        for fault in ('duplicate', 'extra', 'rebind', 'half_null'):
            value = copy.deepcopy(bodies[-1])
            if fault == 'duplicate':
                value['source_cuts'].append(copy.deepcopy(value['source_cuts'][0]))
            elif fault == 'extra':
                value['source_cuts'].append(dict(source=source('extra', 'one'), encoding=None, locator=None))
            elif fault == 'rebind':
                value['source_cuts'][0]['source']['digest'] = 'sha256:' + '2' * 64
            else:
                value['source_cuts'][0]['locator'] = None
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                c.encode(value, 'GrantContent')

    def test_same_source_version_cannot_conflict_between_roles(self):
        _, _, bodies, _ = content_bundle()
        value = copy.deepcopy(bodies[-1])
        a = source('fixture-policy', 'one')
        b = copy.deepcopy(a)
        b['digest'] = 'sha256:' + '3' * 64
        value['sources']['policy_inputs'] = [a]
        value['sources']['lifecycle_inputs'] = [b]
        with self.assertRaisesRegex(c.Rejection, 'content-source-conflict'):
            recut(value)

    def test_projection_status_admission_and_proposal_keep_original_role_boundaries(self):
        _, _, bodies, _ = content_bundle('workorder')
        value = copy.deepcopy(bodies[0])
        known = {'commercial_grant':'ExecutionGrantSnapshot','issuer_status':'ExecutionGrantStatusSnapshot',
                 'admission':'WorkOrderAdmissionDecision'}
        for name, kind in known.items():
            value['sources'][name] = source(kind, name, AUTH)
        value['sources']['proposal'] = source('fixture-bp01-proposal-request', 'one', 'BP01 Execution Authority')
        recut(value)
        c.encode(value, 'GrantContent')
        for name, kind in known.items():
            changed = copy.deepcopy(value)
            changed['sources'][name]['authority'] = 'BusinessApplication'
            with self.subTest(field=name), self.assertRaises(c.Rejection):
                recut(changed)
                c.encode(changed, 'GrantContent')
        value['sources']['proposal'] = source('WorkOrder', 'future-instance', 'BP01 Execution Authority')
        recut(value)
        with self.assertRaisesRegex(c.Rejection, 'content-proposal-not-execution'):
            c.encode(value, 'GrantContent')

    def test_known_role_cannot_borrow_grant_identity_or_choose_grant_issuer_for_policy(self):
        _, _, bodies, _ = content_bundle('child')
        value = copy.deepcopy(bodies[-1])
        value['sources']['policy_inputs'] = [copy.deepcopy(value['ancestors'][0]['grant'])]
        recut(value)
        with self.assertRaisesRegex(c.Rejection, 'content-source-role'):
            c.encode(value, 'GrantContent')

    def test_unknown_original_source_role_or_encoding_is_not_guessed_as_authority(self):
        q, _, bodies, raws = content_bundle('workorder')
        value = copy.deepcopy(bodies[-1])
        value['sources']['policy_inputs'] = [source('fixture-not-selected-policy', 'policy', 'fixture-not-selected-owner')]
        value['bounds']['time']['source_encoding'] = 'unknown-not-a-verifier'
        q, r, changed = replace_last(q, bodies, raws, value)
        out = read(q, r, changed)
        self.assertEqual(out.wire_outcome, 'unresolved')
        self.assertTrue(any('policy sources independently' in x for x in out.remaining_proofs))

    def test_known_execution_or_authorization_fact_cannot_masquerade_as_policy_or_port(self):
        _, _, bodies, _ = content_bundle('workorder')
        for role in ('capability_port', 'capability_profile', 'actor_source', 'policy_inputs', 'lifecycle_inputs'):
            for kind in ('WorkOrder', 'OperationAuthorizationDecision', 'CredentialGrant'):
                value = copy.deepcopy(bodies[0])
                ref = source(kind, 'wrong-role', AUTH)
                value['sources'][role] = [ref] if role.endswith('_inputs') else ref
                recut(value)
                with self.subTest(role=role, kind=kind), self.assertRaisesRegex(c.Rejection, 'content-source-role'):
                    c.encode(value, 'GrantContent')

    def test_explicit_source_gaps_and_unknown_bound_semantics_never_become_permission(self):
        q, r, bodies, raws = content_bundle('workorder')
        out = read(q, r, raws)
        self.assertTrue(all(c.native.is_gap(x) for x in bodies[0]['sources'].values()))
        self.assertEqual(out.wire_outcome, 'unresolved')
        self.assertTrue(any('contraction' in x for x in out.remaining_proofs))
        self.assertFalse(hasattr(out, 'authorized'))

    def test_source_lists_preserve_values_but_do_not_silently_deduplicate(self):
        _, _, bodies, _ = content_bundle('workorder')
        value = copy.deepcopy(bodies[0])
        src = source('fixture-policy', 'one')
        value['sources']['policy_inputs'] = [src, copy.deepcopy(src)]
        recut(value)
        with self.assertRaisesRegex(c.Rejection, 'duplicate-content-source'):
            c.encode(value, 'GrantContent')
        value['sources']['policy_inputs'] = []
        with self.assertRaises(c.Rejection):
            c.encode(value, 'GrantContent')

    def test_declared_value_canonical_bytes_digest_and_unicode_are_checked(self):
        _, _, bodies, _ = content_bundle('workorder')
        for fault in ('canonical', 'digest', 'unicode', 'duplicate_keys'):
            value = copy.deepcopy(bodies[0])
            b = value['bounds']['use']
            if fault == 'canonical':
                b['payload'] += '\n'
            elif fault == 'digest':
                b['payload_digest'] = 'sha256:' + '4' * 64
            elif fault == 'unicode':
                b['payload'] = '"e\\u0301"'
                b['payload_digest'] = c.digest(b['payload'].encode())
            else:
                b['payload'] = '{"x":1,"x":2}'
                b['payload_digest'] = c.digest(b['payload'].encode())
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                c.encode(value, 'GrantContent')

    def test_opaque_value_json_is_not_reinterpreted_as_platform_identity_or_semantic_bound(self):
        q, _, bodies, raws = content_bundle('workorder')
        value = copy.deepcopy(bodies[0])
        value['bounds']['time'] = bound('opaque', dict(space='domain-value', namespace_owner='x', local_identity='n', revision=1))
        q, r, changed = replace_last(q, bodies, raws, value)
        self.assertEqual(read(q, r, changed).wire_outcome, 'unresolved')

    def test_first_issuance_uses_absence_and_has_no_future_creation_reference(self):
        _, _, bodies, _ = content_bundle('root')
        for value in bodies:
            self.assertEqual(value['derivation'], dict(comparison='expected_absence', predecessor=None))
            self.assertEqual(value['creation_lineage'], dict(kind='planned', creation_grant=None))
            c.encode(value, 'GrantContent')
        value = copy.deepcopy(bodies[-1])
        value['derivation']['predecessor'] = grant(value['type'], value['identity']['local_identity'], 'old')
        recut(value)
        with self.assertRaisesRegex(c.Rejection, 'content-predecessor-required'):
            c.encode(value, 'GrantContent')

    def test_successor_preserves_logical_identity_and_can_remain_planned(self):
        q, _, bodies, raws = content_bundle('child')
        value = copy.deepcopy(bodies[-1])
        value['identity']['revision'] = '2'
        value['derivation'] = dict(comparison='expected_predecessor', predecessor=c.content_ref(raws[-1]))
        q, r, changed = replace_last(q, bodies, raws, value)
        self.assertEqual(read(q, r, changed).wire_outcome, 'unresolved')

    def test_existing_successor_binds_creation_grant_but_does_not_prove_creation(self):
        q, _, bodies, raws = content_bundle('root')
        value = copy.deepcopy(bodies[-1])
        old = c.content_ref(raws[-1])
        value['identity']['revision'] = '2'
        value['derivation'] = dict(comparison='expected_predecessor', predecessor=old)
        value['creation_lineage'] = dict(kind='existing', creation_grant=copy.deepcopy(old))
        q, r, changed = replace_last(q, bodies, raws, value)
        out = read(q, r, changed)
        self.assertEqual(out.wire_outcome, 'unresolved')
        self.assertTrue(any('BP01 proposal/creation' in x for x in out.remaining_proofs))

    def test_successor_missing_foreign_or_self_predecessor_rejects(self):
        _, _, bodies, raws = content_bundle()
        for fault in ('missing', 'foreign', 'self'):
            value = copy.deepcopy(bodies[-1])
            value['identity']['revision'] = '2'
            pred = c.content_ref(raws[-1])
            if fault == 'missing':
                pred = None
            elif fault == 'foreign':
                pred['identity']['local_identity'] = 'sibling'
            else:
                pred['identity']['revision'] = '2'
            value['derivation'] = dict(comparison='expected_predecessor', predecessor=pred)
            recut(value)
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                c.encode(value, 'GrantContent')

    def test_existing_creation_lineage_cannot_be_foreign_or_self_reference(self):
        _, _, bodies, raws = content_bundle()
        for fault in ('foreign', 'self'):
            value = copy.deepcopy(bodies[-1])
            old = c.content_ref(raws[-1])
            value['identity']['revision'] = '2'
            value['derivation'] = dict(comparison='expected_predecessor', predecessor=copy.deepcopy(old))
            creation = copy.deepcopy(old)
            if fault == 'foreign':
                creation['identity']['local_identity'] = 'other'
            else:
                creation['identity']['revision'] = '2'
            value['creation_lineage'] = dict(kind='existing', creation_grant=creation)
            recut(value)
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                c.encode(value, 'GrantContent')

    def test_known_denied_noncurrent_and_unknown_stop_before_native_parsing(self):
        q, r, _, _ = content_bundle()
        denied = unknown(q, access='denied')
        self.assertEqual(read(q, denied, object()).reason, 'reported-source-read-denied')
        unresolved = unknown(q, status='damaged')
        self.assertEqual(read(q, unresolved, object()).reason, 'grant-current-knowledge-incomplete')
        r['observations'][-1].update(status='reported_noncurrent', head=grant('AgentRunCapabilityGrant', q['requested']['grant']['identity']['local_identity'], 'next'))
        self.assertEqual(read(q, r, object()).reason, 'reported-grant-noncurrent')

    def test_content_limits_and_noncanonical_bytes_reject_without_normalization(self):
        q, r, bodies, raws = content_bundle('workorder')
        for provided in ((raws[0] + b'\n',), ('text-not-bytes',), tuple(raws * 18), object()):
            with self.subTest(kind=type(provided)), self.assertRaises(c.Rejection):
                read(q, r, provided)
        value = copy.deepcopy(bodies[0])
        value['bounds']['use']['payload'] = '"' + 'x' * 4096 + '"'
        with self.assertRaises(c.Rejection):
            c.encode(value, 'GrantContent')

    def test_aggregate_read_budget_rejects_before_any_native_json_parse(self):
        q, r, _, _ = content_bundle('workorder')
        with self.assertRaisesRegex(c.Rejection, 'content-set-limit'):
            read(q, r, (b'x' * 65536,) * 17)

    def test_planned_wo_and_root_forbid_both_future_execution_identities_in_every_source_position(self):
        for kind in ('workorder', 'root'):
            _, _, bodies, _ = content_bundle(kind)
            base = bodies[-1]
            for future in (base['key']['workorder'], base['root']):
                for position in ('authorization_inputs', 'source_command', 'lineage_inputs', 'bound'):
                    value = copy.deepcopy(base)
                    set_source(value, position, execution_source(future))
                    with self.subTest(kind=kind, target=future['space'], position=position), self.assertRaisesRegex(c.Rejection, 'content-future-execution-source'):
                        c.encode(value, 'GrantContent')

    def test_planned_child_forbids_own_future_execution_in_all_source_positions(self):
        _, _, bodies, _ = content_bundle('child')
        for position in ('authorization_inputs', 'source_command', 'lineage_inputs', 'bound'):
            value = copy.deepcopy(bodies[-1])
            set_source(value, position, execution_source(value['target']))
            with self.subTest(position=position), self.assertRaisesRegex(c.Rejection, 'content-future-execution-source'):
                c.encode(value, 'GrantContent')

    def test_planned_child_keeps_existing_wo_parent_and_parent_oad_source_candidates(self):
        q, _, bodies, raws = content_bundle('child')
        value = copy.deepcopy(bodies[-1])
        value['sources']['authorization_inputs'] = [execution_source(value['key']['workorder'], 'existing'),
                                                   execution_source(value['direct_parent'], 'existing'),
                                                   source('OperationAuthorizationDecision', 'parent-spawn', AUTH)]
        value['bounds']['capability']['source'] = execution_source(value['direct_parent'], 'existing')
        q, r, changed = replace_last(q, bodies, raws, value)
        self.assertEqual(read(q, r, changed).wire_outcome, 'unresolved')

    def test_planned_successor_also_forbids_own_uncreated_execution(self):
        _, _, bodies, raws = content_bundle('child')
        value = copy.deepcopy(bodies[-1])
        value['identity']['revision'] = '2'
        value['derivation'] = dict(comparison='expected_predecessor', predecessor=c.content_ref(raws[-1]))
        set_source(value, 'bound', execution_source(value['target']))
        with self.assertRaisesRegex(c.Rejection, 'content-future-execution-source'):
            c.encode(value, 'GrantContent')

    def test_first_grant_cannot_source_any_revision_of_its_own_logical_identity(self):
        _, _, bodies, _ = content_bundle('workorder')
        for revision in ('1', 'future', '0', 'not-ordered'):
            for dimension in bodies[0]['bounds']:
                value = copy.deepcopy(bodies[0])
                own = grant(value['type'], value['identity']['local_identity'], revision)
                value['bounds'][dimension]['source'] = own
                recut(value)
                with self.subTest(revision=revision, dimension=dimension), self.assertRaisesRegex(c.Rejection, 'content-self-source'):
                    c.encode(value, 'GrantContent')

    def test_successor_only_supports_explicit_exact_predecessor_and_creation_self_history(self):
        q, _, bodies, raws = content_bundle('root')
        value = copy.deepcopy(bodies[-1])
        old = c.content_ref(raws[-1])
        value['identity']['revision'] = '2'
        value['derivation'] = dict(comparison='expected_predecessor', predecessor=copy.deepcopy(old))
        value['creation_lineage'] = dict(kind='existing', creation_grant=copy.deepcopy(old))
        value['bounds']['capability']['source'] = copy.deepcopy(old)
        q, r, changed = replace_last(q, bodies, raws, value)
        self.assertEqual(read(q, r, changed).wire_outcome, 'unresolved')
        for revision in ('future', '0', 'opaque-unlinked'):
            invalid = copy.deepcopy(value)
            invalid['bounds']['capability']['source'] = grant(value['type'], value['identity']['local_identity'], revision)
            recut(invalid)
            with self.subTest(revision=revision), self.assertRaisesRegex(c.Rejection, 'content-self-source'):
                c.encode(invalid, 'GrantContent')

    def test_existing_successor_execution_source_does_not_claim_real_creation_proof(self):
        q, _, bodies, raws = content_bundle('root')
        value = copy.deepcopy(bodies[-1])
        old = c.content_ref(raws[-1])
        value['identity']['revision'] = '2'
        value['derivation'] = dict(comparison='expected_predecessor', predecessor=copy.deepcopy(old))
        value['creation_lineage'] = dict(kind='existing', creation_grant=copy.deepcopy(old))
        set_source(value, 'authorization_inputs', execution_source(value['target'], 'existing'))
        q, r, changed = replace_last(q, bodies, raws, value)
        out = read(q, r, changed)
        self.assertEqual(out.wire_outcome, 'unresolved')
        self.assertTrue(any('BP01 proposal/creation' in x for x in out.remaining_proofs))

    def test_source_cuts_alone_cannot_hide_an_undeclared_future_source(self):
        _, _, bodies, _ = content_bundle('workorder')
        value = copy.deepcopy(bodies[0])
        value['source_cuts'].append(dict(source=execution_source(value['target']), encoding=None, locator=None))
        with self.assertRaisesRegex(c.Rejection, 'content-source-cut-closure'):
            c.encode(value, 'GrantContent')


if __name__ == '__main__':
    unittest.main()
