"""Full synthetic native projections and independent literal source selections."""
import copy
import unittest

import source as s
from test_classification import bundle as classification_bundle, content as classification_content, reselect as reselect_classification
from test_classification import identity, ref, sha, wire, BP03


def projection(kind):
    # This is the original native profile, specified independently of the Adapter.
    lineage = copy.deepcopy(classification_content(kind, 0)['request']['lineage'])
    value = dict(encoding='veronica-commercial-grant-projection-jcs-v1' if kind == 'ExecutionGrantSnapshot'
                         else 'veronica-commercial-grant-status-projection-jcs-v1',
        type=kind, authority=BP03, identity=identity(kind, 'projection', 'v1'), lineage=lineage,
        issuer_source=dict(issuer=copy.deepcopy(lineage['business_application']),
                           identity=identity('ExecutionGrant', 'original-commercial-grant', 'issuer-v1'),
                           payload_digest=sha(b'original BA Grant payload, not a projection or query')),
        observation_reason='independently selected original observation reason',
        verification_reason='independently selected original verification reason',
        applicability_inputs={name:ref('OriginalCommercial' + name.title(), kind + '-' + name)
                              for name in ('freshness', 'expiry', 'supersession', 'revocation')})
    if kind == 'ExecutionGrantStatusSnapshot':
        value['status_source'] = dict(issuer=copy.deepcopy(lineage['business_application']),
            identity=identity('OriginalGrantIssuerStatus', 'original-status', 'status-v3'),
            payload_digest=sha(b'original BA status revision payload, distinct from Grant and projection'))
    return value


def source_ref(value):
    return dict(type=value['type'], authority=value['authority'], identity=copy.deepcopy(value['identity']), digest=sha(wire(value)))


def replace_ref(value, old, new):
    if value == old:
        return copy.deepcopy(new)
    if type(value) is dict:
        return {k:replace_ref(v, old, new) for k,v in value.items()}
    if type(value) is list:
        return [replace_ref(v, old, new) for v in value]
    return value


def seal(f):
    # Explicit fixture reselection, never a production mapper or source reader.
    digest = sha(wire(f['payload']))
    for request in (f['decision']['request'], f['selection']['expected_request']):
        request['payload_digest'] = digest
    for index in range(len(f['classifications'])):
        reselect_classification(f, index, expectation=True)
    return f


def bundle(kind='ExecutionGrantSnapshot', **options):
    f = classification_bundle(kind, **options)
    expected = [projection(k) for k in ('ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot')]
    f['sources'] = [projection(k) for k in ('ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot')]
    f['source_selections'] = [dict(encoding='veronica-native-projection-content-selection-jcs-v1',
                                 expected_ref=source_ref(v), expected_content=v) for v in expected]
    for selection in f['source_selections']:
        kind = selection['expected_ref']['type']
        f = replace_ref(f, ref(kind, 'projection', BP03), selection['expected_ref'])
    return seal(f)


def reselect_source(f, index):
    old = copy.deepcopy(f['source_selections'][index]['expected_ref'])
    value = f['sources'][index]
    new = source_ref(value)
    f['source_selections'][index].update(expected_ref=copy.deepcopy(new), expected_content=copy.deepcopy(value))
    updated = replace_ref(f, old, new)
    f.clear();f.update(updated)
    return seal(f)


def inspect(f):
    return s.bind(wire(f['payload']), wire(f['decision']), wire(f['consumer']), selection_raw=wire(f['selection']),
        handling_raw=wire(f['handling']), handling_selection_raw=wire(f['handling_selection']),
        classification_raws=tuple(map(wire,f['classifications'])),
        classification_selection_raws=tuple(map(wire,f['classification_selections'])),
        source_raws=tuple(map(wire,f['sources'])), source_selection_raws=tuple(map(wire,f['source_selections'])))


class ProjectionSourceContentTests(unittest.TestCase):
    def test_both_targets_bind_complete_both_projection_contents(self):
        for kind in ('ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot'):
            f = bundle(kind);before = wire(f);result = inspect(f)
            self.assertTrue(result.content_matches)
            self.assertEqual(set(result.sources), {wire(source_ref(v)).decode() for v in f['sources']})
            self.assertEqual(len(result.classification.classifications), 4)
            self.assertEqual(wire(f),before)

    def test_maximum_32_classifications_with_two_complete_source_bodies(self):
        f = bundle();f['classifications'] = [];f['classification_selections'] = []
        for coverage,kind,selection in zip(f['handling']['request']['coverage'],
                ('ExecutionGrantSnapshot','ExecutionGrantStatusSnapshot'),f['source_selections']):
            coverage['classifications'] = []
            for index in range(16):
                value = replace_ref(classification_content(kind,index),ref(kind,'projection',BP03),selection['expected_ref'])
                expected = replace_ref(classification_content(kind,index),ref(kind,'projection',BP03),selection['expected_ref'])
                f['classifications'].append(value)
                f['classification_selections'].append(dict(encoding='veronica-projection-classification-selection-jcs-v1',
                    expected_ref=source_ref(expected),**{'expected_'+n:expected[n] for n in ('request','outcome','outputs','reason')}))
                coverage['classifications'].append(dict(decision=source_ref(expected),outputs=copy.deepcopy(expected['outputs'])))
        seal(f);result = inspect(f)
        self.assertTrue(result.content_matches)
        self.assertEqual(len(result.classification.classifications),32)
        self.assertEqual(len(result.sources),2)

    def test_two_independent_sources_may_use_same_native_profile(self):
        f = bundle();value = projection('ExecutionGrantSnapshot');value['identity']['local_identity'] = 'second-independent-native-projection'
        f['sources'][1] = value;reselect_source(f,1)
        result = inspect(f)
        self.assertTrue(result.content_matches)
        self.assertTrue(all('ExecutionGrantSnapshot' in r for r in result.sources))

    def test_reader_and_data_owner_are_independent_and_access_scope_is_unproven(self):
        f = bundle();reader = f['consumer']['authorization_context']['lineage']['principal']
        self.assertNotEqual(reader, f['sources'][0]['lineage']['principal'])
        self.assertNotEqual(reader, f['classifications'][0]['request']['owner'])
        result = inspect(f)
        self.assertTrue(result.content_matches)
        self.assertIn('profile_applicability_and_actual_identity_existence', result.remaining_proofs)
        self.assertIn('data_side_subject_lineage_owner_and_source_mapping', result.remaining_proofs)

    def test_full_negative_handling_and_unresolved_empty_classification_contents(self):
        f = bundle(handling='denied', oad='denied', classification='unresolved')
        result = inspect(f)
        self.assertTrue(result.content_matches)
        self.assertEqual(result.classification.handling.native_outcome,'denied')
        self.assertTrue(all(o == 'unresolved' for _,o in result.classification.classifications))

    def test_transport_pair_order_does_not_change_source_or_classification_sequences(self):
        f = bundle();result = inspect(f)
        f['sources'].reverse();f['source_selections'].reverse()
        self.assertEqual(inspect(f),result)

    def test_full_projection_hash_is_not_original_ba_grant_or_status_hash(self):
        for index in (0,1):
            f = bundle();choice = f['source_selections'][index]
            for field in ('issuer_source', *(['status_source'] if index == 1 else [])):
                changed = copy.deepcopy(f);changed['source_selections'][index]['expected_ref']['digest'] = choice['expected_content'][field]['payload_digest']
                with self.subTest(index=index,field=field),self.assertRaises(s.q.Rejection): inspect(changed)

    def test_selected_reference_cannot_borrow_request_query_or_lineage_hash(self):
        for part in ('payload', 'lineage'):
            f = bundle();value = f['payload'] if part == 'payload' else f['sources'][0]['lineage']
            f['source_selections'][0]['expected_ref']['digest'] = sha(wire(value))
            with self.subTest(part=part),self.assertRaises(s.q.Rejection): inspect(f)

    def test_changed_complete_observation_or_verification_cannot_borrow_original_ref(self):
        for field in ('observation_reason','verification_reason'):
            f = bundle();f['sources'][0][field] = 'changed selected native content'
            with self.subTest(field=field),self.assertRaises(s.q.Rejection): inspect(f)

    def test_full_independent_source_expectation_is_not_only_a_reference(self):
        for field in ('observation_reason','verification_reason','applicability_inputs','issuer_source'):
            f = bundle();choice = f['source_selections'][0]
            if field in ('observation_reason','verification_reason'):choice['expected_content'][field] = 'changed independent expectation'
            elif field == 'applicability_inputs':choice['expected_content'][field]['expiry'] = ref('OtherExpiry', 'independent-expiry')
            else:choice['expected_content'][field]['payload_digest'] = sha(b'other original payload')
            with self.subTest(field=field),self.assertRaises(s.q.Rejection): inspect(f)

    def test_changed_source_ref_is_checked_against_dhd_and_dcd_not_only_selection(self):
        f = bundle();f['sources'][0]['verification_reason'] = 'different source version content'
        f['source_selections'][0].update(expected_content=copy.deepcopy(f['sources'][0]), expected_ref=source_ref(f['sources'][0]))
        with self.assertRaises(s.q.Rejection): inspect(f)

    def test_native_lineage_must_match_all_actual_and_expected_data_classifications(self):
        for index in (0,1):
            f = bundle();f['sources'][index]['lineage']['principal']['local_identity'] = 'different-source-data-principal'
            reselect_source(f,index)
            with self.subTest(index=index),self.assertRaisesRegex(s.q.Rejection,'projection-classification-data-lineage'):
                inspect(f)

    def test_known_data_lineage_conflict_not_hidden_by_another_dcd_lineage_gap(self):
        f = bundle();f['sources'][0]['lineage']['principal']['local_identity'] = 'different-source-principal'
        reselect_source(f,0)
        f['classifications'][0]['request']['lineage'] = {'gap':'first DCD lineage unavailable'}
        reselect_classification(f,0)
        with self.assertRaisesRegex(s.q.Rejection,'projection-classification-data-lineage'):inspect(f)

    def test_data_lineage_gap_is_not_filled_by_full_native_projection(self):
        for place in ('native','selection'):
            f = bundle();request = f['classifications'][0]['request'] if place == 'native' else f['classification_selections'][0]['expected_request']
            request['lineage'] = {'gap':'unestablished data lineage'}
            if place == 'native':reselect_classification(f,0)
            result = inspect(f)
            self.assertFalse(result.content_matches)
            self.assertTrue(any(p.endswith('.lineage') for p in result.declared_gaps))
            self.assertEqual(request['lineage'],{'gap':'unestablished data lineage'})

    def test_original_source_issuer_stays_bound_to_its_own_business_application(self):
        for index,field in ((0,'issuer_source'),(1,'issuer_source'),(1,'status_source')):
            f = bundle();f['sources'][index][field]['issuer']['local_identity'] = 'different-business-application'
            with self.subTest(index=index,field=field),self.assertRaises(s.q.Rejection):inspect(f)

    def test_same_original_source_version_conflicting_digest_rejects(self):
        f = bundle();f['sources'][1]['issuer_source']['payload_digest'] = sha(b'conflicting same original issuer fact version')
        reselect_source(f,1)
        with self.assertRaisesRegex(s.q.Rejection,'projection-original-source-conflict'):inspect(f)

    def test_distinct_original_grant_and_status_targets_need_not_be_a_spawn_pair(self):
        f = bundle();f['sources'][1]['issuer_source']['identity']['local_identity'] = 'independent-original-commercial-grant'
        reselect_source(f,1)
        self.assertTrue(inspect(f).content_matches)

    def test_distinct_original_revision_has_independent_payload_digest(self):
        f = bundle();f['sources'][1]['issuer_source']['identity']['revision'] = 'issuer-v2'
        f['sources'][1]['issuer_source']['payload_digest'] = sha(b'new immutable original issuer source revision')
        reselect_source(f,1)
        self.assertTrue(inspect(f).content_matches)

    def test_original_status_gap_remains_gap_even_with_matching_full_body_selection(self):
        f = bundle();f['sources'][1]['status_source'] = {'gap':'original status source unavailable'}
        reselect_source(f,1)
        result = inspect(f)
        self.assertFalse(result.content_matches)
        self.assertTrue(any(p.endswith('.status_source') for p in result.declared_gaps))

    def test_full_source_selection_is_literal_not_partial_gap_template_for_other_bytes(self):
        f = bundle();f['source_selections'][1]['expected_content']['status_source'] = {'gap':'not the selected source payload'}
        with self.assertRaises(s.q.Rejection):inspect(f)

    def test_original_applicability_gaps_remain_unknown_and_other_known_conflict_rejects(self):
        f = bundle();f['sources'][0]['applicability_inputs']['freshness'] = {'gap':'current freshness source unavailable'}
        reselect_source(f,0)
        self.assertFalse(inspect(f).content_matches)
        f['sources'][1]['issuer_source']['payload_digest'] = sha(b'conflicting same original version')
        reselect_source(f,1)
        with self.assertRaises(s.q.Rejection):inspect(f)

    def test_joint_reference_fork_between_projection_and_classification_rejects(self):
        f = bundle();policy = copy.deepcopy(f['classifications'][0]['request']['classifier_policy']);policy['digest'] = sha(b'forked policy also named in source')
        f['sources'][0]['applicability_inputs']['expiry'] = policy
        reselect_source(f,0)
        with self.assertRaises(s.q.Rejection):inspect(f)

    def test_complete_other_coverage_source_cannot_be_omitted(self):
        for index in (0,1):
            f = bundle();f['sources'].pop(index);f['source_selections'].pop(index)
            with self.subTest(index=index),self.assertRaisesRegex(s.q.Rejection,'source-missing-body'):inspect(f)

    def test_duplicate_source_body_rejects(self):
        f = bundle();f['sources'][1] = copy.deepcopy(f['sources'][0]);f['source_selections'][1] = copy.deepcopy(f['source_selections'][0])
        with self.assertRaisesRegex(s.q.Rejection,'source-duplicate-body'):inspect(f)

    def test_unselected_extra_source_body_cannot_fill_unknown_coverage(self):
        f = bundle();source = f['sources'][1];source['identity']['local_identity'] = 'unselected-other-source'
        f['source_selections'][1].update(expected_ref=source_ref(source),expected_content=copy.deepcopy(source))
        with self.assertRaises(s.q.Rejection):inspect(f)

    def test_native_source_wrong_kind_owner_version_and_encoding_reject(self):
        for field in ('type','authority','revision','encoding'):
            f = bundle()
            if field == 'revision':del f['sources'][0]['identity']['revision']
            else:f['sources'][0][field] = 'wrong-source-field'
            with self.subTest(field=field),self.assertRaises(s.q.Rejection):inspect(f)

    def test_original_applicability_cannot_import_known_downstream_authorization(self):
        f = bundle();f['sources'][0]['applicability_inputs']['expiry'] = ref('OperationAuthorizationDecision','downstream-read-oad',BP03)
        reselect_source(f,0)
        with self.assertRaises(s.q.Rejection):inspect(f)

    def test_complete_source_results_still_supply_no_authentication_currentness_or_access(self):
        f = bundle();result = inspect(f)
        self.assertEqual(inspect(f),result)
        self.assertEqual(result.remaining_proofs,s.q.UNPROVEN)
        self.assertEqual(len(result.remaining_proofs),10)
        for field in ('permission','authenticated','current','eligible','admitted','consume','read_allowed'):
            self.assertNotIn(field,vars(result))

    def test_source_selection_and_native_content_are_closed_canonical_and_nfc(self):
        f = bundle();raw = wire(f['source_selections'][0])
        self.assertEqual(s.encode_selection(s.decode_selection(raw)),raw)
        for extra in ('current','owner','subject','read_query_digest','not_required'):
            value = copy.deepcopy(f['source_selections'][0]);value[extra] = 'invented'
            with self.subTest(extra=extra),self.assertRaises(s.q.Rejection):s.encode_selection(value)
        for bad in (b' '+raw,raw+b'\n',b'{"encoding":"x","encoding":"y"}',b'\xff'):
            with self.assertRaises(s.q.Rejection):s.decode_selection(bad)
        value = copy.deepcopy(f['sources'][0]);value['observation_reason'] = 'e\u0301'
        with self.assertRaises(s.q.Rejection):s.decode_content(wire(value))
        for bad in (b'[]',b'{"type":[]}',b'{"type":"OperationAuthorizationDecision"}'):
            with self.assertRaises(s.q.Rejection):s.decode_content(bad)

    def test_source_collections_count_frame_and_total_limits_precede_parse(self):
        f = bundle();args = (wire(f['payload']),wire(f['decision']),wire(f['consumer']))
        kwargs = dict(selection_raw=wire(f['selection']),handling_raw=wire(f['handling']),handling_selection_raw=wire(f['handling_selection']),
                      classification_raws=tuple(map(wire,f['classifications'])),classification_selection_raws=tuple(map(wire,f['classification_selections'])))
        for raw,selected in ((None,()),((b'{}',)*3,(b'{}',)*3),((b'x'*65537,),(b'{}',)),((b'{}',),()),(('text',),(b'{}',))):
            with self.assertRaises(s.q.Rejection):s.bind(*args,**kwargs,source_raws=raw,source_selection_raws=selected)
        with self.assertRaises(s.q.Rejection):s.decode_selection(b'x'*65537)


if __name__ == '__main__':
    unittest.main()
