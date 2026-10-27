"""Binding/rejection/unknown interface tests, never Grant issuance or business use."""
import copy
import json
import unittest
from unittest.mock import patch
import grant_read as c
from fixtures import AUTH, assess, binding, grant, query, reply, unknown


class GrantReadTests(unittest.TestCase):
    def test_workorder_root_child_and_deep_read_remain_unverified(self):
        for kind in ('workorder', 'root', 'child', 'grandchild'):
            with self.subTest(kind=kind):
                q = query(kind)
                out = assess(q, reply(q))
                self.assertEqual((out.wire_outcome, out.reason),
                                 ('unresolved', 'grant-source-authentication-currentness-unproven'))
                self.assertEqual(out.assurance, 'unverified_source_candidate')
                self.assertEqual(out.remaining_proofs, c.UNPROVEN)
                for field in ('authorized', 'authenticated', 'grant_issued', 'gate_passed', 'source_current', 'usable'):
                    self.assertFalse(hasattr(out, field))

    def test_exact_ref_roundtrip_and_each_identity_dimension(self):
        for kind in c.GRANT_FOR.values():
            original = grant(kind, 'one')
            raw = c.encode(original, 'GrantRef')
            self.assertEqual(c.decode(raw, 'GrantRef'), original)
            for fault in ('authority', 'namespace', 'kind', 'revision', 'digest', 'identity', 'alias'):
                with self.subTest(kind=kind, fault=fault):
                    value = copy.deepcopy(original)
                    if fault == 'authority':
                        value['authority'] = 'BP01 Execution Authority'
                    elif fault == 'namespace':
                        value['identity']['namespace_owner'] = 'caller'
                    elif fault == 'kind':
                        value['identity']['space'] = 'AgentRunCapabilityGrant' if kind.startswith('WorkOrder') else 'WorkOrderCapabilityGrant'
                    elif fault == 'revision':
                        del value['identity']['revision']
                    elif fault == 'digest':
                        value['digest'] = 'unknown'
                    elif fault == 'identity':
                        value['identity']['local_identity'] = ''
                    else:
                        value['identity']['revision'] = 'latest'
                    with self.assertRaises(c.Rejection):
                        c.encode(value, 'GrantRef')

    def test_arbitrary_digests_or_owner_labels_do_not_prove_native_content(self):
        q = query()
        q['requested']['grant']['digest'] = 'sha256:' + '0' * 64
        out = assess(q, reply(q))
        self.assertEqual(out.wire_outcome, 'unresolved')
        self.assertTrue(any('actual immutable Grant content' in x for x in out.remaining_proofs))

    def test_workorder_key_and_slot_type_are_not_interchangeable(self):
        for fault in ('domain', 'authority', 'workorder', 'slot_kind', 'versioned_target', 'planned_reference'):
            with self.subTest(fault=fault):
                q = query('workorder')
                if fault == 'domain':
                    q['key']['domain'] = 'execution.workorder'
                elif fault == 'authority':
                    q['key']['authority'] = 'BP01 Execution Authority'
                elif fault == 'workorder':
                    q['key']['workorder']['local_identity'] = 'other'
                elif fault == 'slot_kind':
                    q['requested']['grant'] = grant('AgentRunCapabilityGrant', 'one')
                elif fault == 'versioned_target':
                    q['requested']['target']['revision'] = 'future'
                else:
                    q['requested']['grant']['type'] = 'PlannedTargetRef'
                with self.assertRaises(c.Rejection):
                    c.encode(q, 'GrantReadQuery')

    def test_product_lineage_fields_are_required_and_typed(self):
        for name in query()['key']['lineage']:
            for fault in ('missing', 'wrong_type'):
                q = query()
                if fault == 'missing':
                    del q['key']['lineage'][name]
                else:
                    q['key']['lineage'][name]['space'] = 'Tenant' if name != 'tenant' else 'Principal'
                with self.subTest(name=name, fault=fault), self.assertRaises(c.Rejection):
                    c.encode(q, 'GrantReadQuery')

    def test_reader_lineage_is_independent_and_must_match_finite_profile(self):
        for name in query()['key']['lineage']:
            q = query()
            q['context']['reader']['lineage'][name]['local_identity'] = 'other'
            with self.subTest(name=name), self.assertRaisesRegex(c.Rejection, 'reader-lineage-binding'):
                c.encode(q, 'GrantReadQuery')
        q = query()
        q['context']['reader']['kind'] = 'veronica_service'
        with self.assertRaises(c.Rejection):
            c.encode(q, 'GrantReadQuery')

    def test_complete_independent_query_digest_prevents_old_reply_reuse(self):
        for fault in ('request_id', 'purpose', 'consumer_digest', 'client', 'requested', 'ancestor'):
            with self.subTest(fault=fault):
                q = query()
                r = reply(q)
                if fault == 'request_id':
                    q['context']['request_id'] = 'next'
                elif fault == 'purpose':
                    q['context']['purpose'] = 'different-purpose'
                elif fault == 'consumer_digest':
                    q['context']['consumer_request_digest'] = c.digest(b'different-request')
                elif fault == 'client':
                    q = query(client='b')
                elif fault == 'requested':
                    q['requested']['grant']['digest'] = 'sha256:' + '1' * 64
                else:
                    q['expected_ancestors'][1]['grant']['identity']['revision'] = '2'
                with self.assertRaisesRegex(c.Rejection, 'read-request-binding'):
                    assess(q, r)

    def test_self_updated_digest_does_not_hide_wrong_key_or_observations(self):
        q = query()
        for fault in ('key', 'target', 'ref_digest'):
            r = reply(q)
            if fault == 'key':
                r['key']['lineage']['tenant']['local_identity'] = 'other'
                r['cut']['key'] = copy.deepcopy(r['key'])
            elif fault == 'target':
                r['observations'][-1]['binding']['target']['local_identity'] = 'other'
            else:
                entry = r['observations'][-1]
                entry['binding']['grant']['digest'] = 'sha256:' + '2' * 64
                entry['head'] = copy.deepcopy(entry['binding']['grant'])
            with self.subTest(fault=fault), self.assertRaisesRegex(c.Rejection, 'read-(key|observation)-binding'):
                assess(q, r)

    def test_two_client_tenant_principal_boundaries_do_not_merge(self):
        a, b = query(client='a'), query(client='b')
        for q in (a, b):
            self.assertEqual(assess(q, reply(q)).wire_outcome, 'unresolved')
        crossed = reply(b)
        crossed['request_digest'] = c.digest(c.encode(a, 'GrantReadQuery'))
        with self.assertRaisesRegex(c.Rejection, 'read-key-binding'):
            assess(a, crossed)

    def test_requested_and_known_ancestor_slots_are_unique(self):
        for fault in ('duplicate_slot', 'reused_grant', 'self_ancestor', 'missing_wo', 'foreign_wo', 'wo_extra_ancestor'):
            q = query()
            if fault == 'duplicate_slot':
                q['expected_ancestors'].append(copy.deepcopy(q['expected_ancestors'][-1]))
            elif fault == 'reused_grant':
                q['requested']['grant'] = copy.deepcopy(q['expected_ancestors'][-1]['grant'])
            elif fault == 'self_ancestor':
                q['expected_ancestors'].append(copy.deepcopy(q['requested']))
            elif fault == 'missing_wo':
                q['expected_ancestors'].pop(0)
            elif fault == 'foreign_wo':
                q['expected_ancestors'][0]['target']['local_identity'] = 'other-wo'
            else:
                q = query('workorder')
                q['expected_ancestors'] = [binding('AgentRun', 'extra')]
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                c.encode(q, 'GrantReadQuery')

    def test_no_missing_extra_duplicate_or_reordered_observations(self):
        for fault in ('missing', 'extra', 'duplicate', 'reordered'):
            q = query('grandchild')
            r = reply(q)
            if fault == 'missing':
                r['observations'].pop(1)
            elif fault == 'extra':
                extra = copy.deepcopy(r['observations'][1])
                extra['binding'] = binding('AgentRun', 'extra')
                extra['head'] = copy.deepcopy(extra['binding']['grant'])
                r['observations'].insert(1, extra)
            elif fault == 'duplicate':
                r['observations'].insert(1, copy.deepcopy(r['observations'][1]))
            else:
                r['observations'][1:3] = reversed(r['observations'][1:3])
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                assess(q, r)

    def test_jointly_omitted_actual_parent_is_not_proven_complete(self):
        q = query('child')
        q['expected_ancestors'].pop()  # No native Grant body to prove this child's actual parent.
        out = assess(q, reply(q))
        self.assertEqual(out.wire_outcome, 'unresolved')
        self.assertTrue(any('actual required ancestor closure' in x for x in out.remaining_proofs))

    def test_precreate_protected_read_has_no_future_execution_precondition(self):
        for kind in ('workorder', 'root', 'child'):
            q = query(kind)
            self.assertEqual(q['context']['phase'], 'protected_source_read')
            self.assertEqual(assess(q, reply(q)).wire_outcome, 'unresolved')
            for field in ('committed_creation_binding', 'current_execution', 'create_oad', 'spawn_decision'):
                q['context'][field] = 'invented-future-input'
                with self.assertRaises(c.Rejection):
                    c.encode(q, 'GrantReadQuery')
                del q['context'][field]

    def test_current_head_must_match_all_exact_reference_components(self):
        for field in ('type', 'authority', 'namespace_owner', 'local_identity', 'revision', 'digest'):
            q = query()
            r = reply(q)
            h = r['observations'][-1]['head']
            if field in ('type', 'authority', 'digest'):
                h[field] = 'sha256:' + '3' * 64 if field == 'digest' else 'foreign'
            else:
                h['identity'][field] = 'foreign'
            with self.subTest(field=field), self.assertRaises(c.Rejection):
                assess(q, r)

    def test_reported_noncurrent_is_not_current_permission(self):
        q = query()
        r = reply(q)
        entry = r['observations'][-1]
        old = entry['binding']['grant']
        entry.update(status='reported_noncurrent', head=grant(old['type'], old['identity']['local_identity'], '2'))
        self.assertEqual((assess(q, r).wire_outcome, assess(q, r).reason), ('blocked', 'reported-grant-noncurrent'))

    def test_same_version_different_digest_is_not_a_successor(self):
        q = query()
        r = reply(q)
        entry = r['observations'][-1]
        entry['status'] = 'reported_noncurrent'
        entry['head']['digest'] = 'sha256:' + '4' * 64
        with self.assertRaisesRegex(c.Rejection, 'version-digest-conflict'):
            assess(q, r)

    def test_other_logical_grant_or_sibling_cannot_be_current_head(self):
        q = query()
        r = reply(q)
        r['observations'][-1].update(status='reported_noncurrent', head=grant('AgentRunCapabilityGrant', 'sibling'))
        with self.assertRaisesRegex(c.Rejection, 'head-logical-identity'):
            assess(q, r)

    def test_unknown_unavailable_damaged_and_multihead_cannot_choose_winner(self):
        for status in ('unknown', 'unavailable', 'damaged', 'multiply_current'):
            with self.subTest(status=status):
                q = query()
                r = unknown(q, status)
                self.assertEqual(assess(q, r).wire_outcome, 'unresolved')
                r['cut'] = reply(q)['cut']
                r['observations'][-1]['head'] = copy.deepcopy(q['requested']['grant'])
                with self.assertRaisesRegex(c.Rejection, 'unknown-head-winner'):
                    assess(q, r)

    def test_absent_head_is_not_fabricated_current_or_noncurrent(self):
        for status in ('reported_current', 'reported_noncurrent'):
            q = query()
            r = unknown(q)
            r['observations'][-1]['status'] = status
            with self.subTest(status=status), self.assertRaisesRegex(c.Rejection, 'head-cut-required'):
                assess(q, r)

    def test_read_access_negative_and_unknown_are_independent(self):
        q = query()
        for access, outcome in (('denied', 'blocked'), ('unknown', 'unresolved')):
            r = unknown(q, access=access)
            self.assertEqual(assess(q, r).wire_outcome, outcome)
            r['cut'] = reply(q)['cut']
            with self.assertRaisesRegex(c.Rejection, 'access-cut-conflict'):
                assess(q, r)

    def test_current_knowledge_requires_its_own_typed_readable_cut(self):
        q = query()
        for fault in ('none', 'encoding', 'owner', 'key', 'token', 'access'):
            r = reply(q)
            if fault == 'none':
                r['cut'] = None
            elif fault == 'encoding':
                r['cut']['encoding'] = 'global-snapshot'
            elif fault == 'owner':
                r['cut']['authority'] = 'BP01 Execution Authority'
            elif fault == 'key':
                r['cut']['key']['workorder']['local_identity'] = 'other'
            elif fault == 'token':
                r['cut']['token'] = ''
            else:
                r['read_access'] = 'unknown'
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                assess(q, r)

    def test_fresh_cut_token_is_not_content_digest_or_global_boundary_proof(self):
        q = query()
        r = reply(q)
        for token in ('fresh-own-cut-A', 'fresh-own-cut-B'):
            r['cut']['token'] = token
            self.assertNotEqual(token, q['requested']['grant']['digest'])
            out = assess(q, r)
            self.assertEqual(out.wire_outcome, 'unresolved')
            self.assertTrue(any('ordering' in x for x in out.remaining_proofs))

    def test_known_restriction_blocks_a_positive_inference_with_same_child_bytes(self):
        q = query()
        r = reply(q)
        r['restrictions'] = [dict(source=copy.deepcopy(q['expected_ancestors'][0]['grant']), detail='reported ancestor revocation')]
        self.assertEqual(assess(q, r).reason, 'reported-grant-restriction')
        r['restrictions'][0]['source'] = grant('WorkOrderCapabilityGrant', 'other')
        with self.assertRaisesRegex(c.Rejection, 'restriction-source-binding'):
            assess(q, r)

    def test_explicit_gap_does_not_become_an_empty_required_set(self):
        q = query()
        r = reply(q)
        r['gaps'] = ['actual ancestor closure not established']
        self.assertEqual(assess(q, r).reason, 'explicit-source-gap')
        r['gaps'].append(r['gaps'][0])
        with self.assertRaisesRegex(c.Rejection, 'gap-order'):
            assess(q, r)

    def test_restrictions_are_not_silently_sorted_deduplicated_or_unbound(self):
        q = query()
        r = reply(q)
        item = dict(source=copy.deepcopy(q['requested']['grant']), detail='reported bound change')
        r['restrictions'] = [item, copy.deepcopy(item)]
        with self.assertRaisesRegex(c.Rejection, 'restriction-order'):
            assess(q, r)
        r['restrictions'] = [dict(item, detail='z'), dict(item, detail='a')]
        with self.assertRaisesRegex(c.Rejection, 'restriction-order'):
            assess(q, r)

    def test_missing_source_and_each_current_reassessment_are_not_cached(self):
        q = query()
        self.assertEqual(assess(q, None).reason, 'missing-grant-source-read')
        self.assertEqual(assess(q, reply(q)).reason, 'grant-source-authentication-currentness-unproven')
        r = unknown(q, 'damaged')
        self.assertEqual(assess(q, r).reason, 'grant-current-knowledge-incomplete')
        self.assertEqual(assess(q, None).reason, 'missing-grant-source-read')

    def test_payload_cannot_add_self_assurance_or_external_fact_proof(self):
        q = query()
        for key in ('authenticated', 'authorized', 'signature', 'gate_passed', 'business_issuer_current',
                    'current_execution', 'source_body', 'global_snapshot', 'physical_fence'):
            r = reply(q)
            r[key] = 'self-claim'
            with self.subTest(key=key), self.assertRaises(c.Rejection):
                assess(q, r)

    def test_canonical_parse_rejects_duplicate_keys_bom_and_whitespace(self):
        raw = c.encode(query(), 'GrantReadQuery')
        for bad in (raw + b'\n', b'\xef\xbb\xbf' + raw, b'{"x":"a","x":"b"}', raw.decode()):
            with self.subTest(bad_type=type(bad)), self.assertRaises(c.Rejection):
                c.decode(bad, 'GrantReadQuery')
        self.assertEqual(c.decode(raw, 'GrantReadQuery'), query())

    def test_encode_does_not_normalize_noncanonical_unicode_or_mutate_input(self):
        q = query()
        original = copy.deepcopy(q)
        assess(q, reply(q))
        self.assertEqual(q, original)
        q['context']['purpose'] = 'e\u0301'
        with self.assertRaisesRegex(c.Rejection, 'noncanonical-unicode'):
            c.encode(q, 'GrantReadQuery')
        self.assertEqual(q['context']['purpose'], 'e\u0301')

    def test_nonstring_identity_components_raise_protocol_rejection(self):
        for value in (None, True, 1, [], {}):
            q = query()
            q['requested']['grant']['identity']['revision'] = value
            with self.subTest(value=value), self.assertRaises(c.Rejection):
                c.encode(q, 'GrantReadQuery')

    def test_wire_limits_and_unsupported_message_kinds_fail_closed(self):
        q = query()
        q['context']['purpose'] = 'x' * 65537
        with self.assertRaises(c.Rejection):
            c.encode(q, 'GrantReadQuery')
        q = query()
        for i in range(17):
            q['expected_ancestors'].append(binding('AgentRun', 'extra-' + str(i)))
        with self.assertRaises(c.Rejection):
            c.encode(q, 'GrantReadQuery')
        for kind in ('Grant', 'GrantIssueCommand', 'AuthorizationDecision', 'latest'):
            with self.assertRaisesRegex(c.Rejection, 'message-kind'):
                c.encode({}, kind)

    def test_digest_requires_exact_sha256_spelling_without_final_newline(self):
        value = grant('AgentRunCapabilityGrant', 'one')
        value['digest'] += '\n'
        with self.assertRaises(c.Rejection):
            c.encode(value, 'GrantRef')
        q = query()
        q['context']['consumer_request_digest'] += '\n'
        with self.assertRaises(c.Rejection):
            c.encode(q, 'GrantReadQuery')

    def test_nonidentity_tokens_reject_control_characters_at_the_end(self):
        q = query()
        q['context']['request_id'] += '\n'
        with self.assertRaises(c.Rejection):
            c.encode(q, 'GrantReadQuery')
        q = query()
        r = reply(q)
        r['cut']['token'] += '\n'
        with self.assertRaises(c.Rejection):
            c.encode(r, 'GrantReadCandidate')

    def test_owned_schema_uses_no_external_retrieval(self):
        c._validators.cache_clear()
        with patch.object(c.common, 'no_retrieve', side_effect=AssertionError('no retrieval')):
            self.assertEqual(assess(query(), reply(query())).wire_outcome, 'unresolved')
        schema = json.loads((c.ROOT / 'protocol.schema.json').read_text())
        def refs(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    if key == '$ref':
                        self.assertTrue(item.startswith('#/'))
                    refs(item)
            elif isinstance(value, list):
                for item in value:
                    refs(item)
        refs(schema)


if __name__ == '__main__':
    unittest.main()
