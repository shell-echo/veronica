"""Declared native Handling bindings, never original classification or permission."""
import copy
import unittest
from unittest.mock import patch
from fixtures import c, source, identity
from projection_read_fixtures import HANDLING, HANDLING_EXPECTATION, ACCESS, shared_handling, install_read_authorizations
from test_commercial_projection_read import bundle, read, access, PROTECTED, ROLES
from test_issuer_status import GAP, select_oad
from test_grant_values import bundle as initial_value_bundle, expectation as initial_value_expectation


def expected(f, role, change):
    values=copy.deepcopy(f['handling_expectations']);change(values[role])
    return [c.encode(v,HANDLING_EXPECTATION) for v in values.values()]


def select(f, role, change, *, same_request=False):
    """Select new original bytes/Ref, preserving independent request unless explicit."""
    f=copy.deepcopy(f);value=f['handling_bodies'][role];change(value)
    raw=c.encode(value,HANDLING);ref=c.native.content_reference(value,raw,c)
    f['handling_raws'][role]=raw;f['projection_access_bases'][role]['handling']=copy.deepcopy(ref)
    f['handling_expectations'][role]['requested']=copy.deepcopy(ref)
    if same_request:f['handling_expectations'][role]['request']=copy.deepcopy(value['request'])
    f['projection_access_raws']=[c.encode(v,ACCESS) for v in f['projection_access_bases'].values()]
    f['handling_expectation_raws']=[c.encode(v,HANDLING_EXPECTATION) for v in f['handling_expectations'].values()]
    install_read_authorizations(f)
    f['projection_access_raws']=[c.encode(v,ACCESS) for v in f['projection_access_bases'].values()]
    return f


class ProjectionHandlingTests(unittest.TestCase):
    def test_class_outputs_are_identity_tuples_without_payload_fact_metadata(self):
        value=copy.deepcopy(bundle()['handling_bodies'][ROLES[0]])
        outputs=[identity('fixture-governed-class','class-zeta','fixture-class-namespace'),
                 identity('fixture-governed-class','class-alpha','fixture-class-namespace')]
        value['request']['coverage'][0]['classifications'][0]['outputs']=outputs
        raw=c.encode(value,HANDLING)
        self.assertEqual(c.decode(raw,HANDLING)['request']['coverage'][0]['classifications'][0]['outputs'],outputs)
        for key in ('authority','digest','type'):
            changed=copy.deepcopy(value);changed['request']['coverage'][0]['classifications'][0]['outputs'][0][key]='invented-fact'
            with self.assertRaises(c.Rejection):c.encode(changed,HANDLING)

    def test_class_identity_version_is_optional_not_an_immutable_source_requirement(self):
        for revision in (None,'explicit-class-identity-version'):
            value=copy.deepcopy(bundle()['handling_bodies'][ROLES[0]])
            output=identity('fixture-governed-class','independently-declared','fixture-class-namespace')
            if revision is not None:output['revision']=revision
            value['request']['coverage'][0]['classifications'][0]['outputs']=[output]
            self.assertEqual(c.decode(c.encode(value,HANDLING),HANDLING)['request']['coverage'][0]['classifications'][0]['outputs'],[output])

    def test_child_and_deep_all_matching_still_unverified_seven_proofs(self):
        for kind in ('child','grandchild'):
            out=read(bundle(kind))
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved',c.commercial.STATUS_FINAL,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            for k in ('authorized','authenticated','usable'):self.assertNotIn(k,out.__dict__)

    def test_both_carriers_closed_required_without_permission_current_or_head(self):
        f=bundle()
        for kind,value in ((HANDLING,f['handling_bodies'][ROLES[0]]),(HANDLING_EXPECTATION,f['handling_expectations'][ROLES[0]])):
            for field in (*value,'authenticated','head','key','current','read_authorization','payload_digest'):
                v=copy.deepcopy(value)
                if field in v:del v[field]
                else:v[field]=True
                with self.subTest(kind=kind,field=field),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_request_and_predicate_fields_are_required_and_closed(self):
        value=bundle()['handling_bodies'][ROLES[0]]
        for field in (*value['request'],'data_scope'):
            v=copy.deepcopy(value)
            if field in v['request']:del v['request'][field]
            else:v['request'][field]='implicit target'
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(v,HANDLING)
        for field in value['request']['predicates']:
            v=copy.deepcopy(value);del v['request']['predicates'][field]
            with self.assertRaises(c.Rejection):c.encode(v,HANDLING)

    def test_type_owner_and_exact_version_are_not_caller_labels(self):
        value=bundle()['handling_bodies'][ROLES[0]]
        for field in ('type','authority','revision','space'):
            v=copy.deepcopy(value)
            if field=='revision':del v['identity']['revision']
            elif field=='space':v['identity']['space']='OperationAuthorizationDecision'
            else:v[field]='wrong'
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(v,HANDLING)

    def test_role_map_bytes_and_budgets_are_bounded(self):
        f=bundle()
        for value in ([],b'bytes',{'unknown':b'{}'},{ROLES[0]:'source.json'},{ROLES[0]:b' '*65537}):
            with self.subTest(value_type=type(value)),self.assertRaises(c.Rejection):read(f,projection_handling_contents=value)
        for value in (None,b'bytes',[f['handling_expectation_raws'][0]]*3,['source.json']):
            with self.assertRaises(c.Rejection):read(f,projection_handling_expectations=value)
        q,r,_,raws=initial_value_bundle('workorder')
        args=dict(source_contents=raws,value_expectations=[c.encode(initial_value_expectation(q),'GrantValueExpectation')])
        for changes in ({'projection_handling_contents':{ROLES[0]:b'not-json'}},
                        {'projection_handling_expectations':f['handling_expectation_raws']}):
            with self.assertRaisesRegex(c.Rejection,'unexpected-authorization-native-input'):
                c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),**args,**changes)

    def test_duplicate_expectation_roles_reject(self):
        f=bundle();raw=f['handling_expectation_raws'][0]
        with self.assertRaisesRegex(c.Rejection,'duplicate-projection-read-role'):read(f,projection_handling_expectations=[raw,raw])

    def test_missing_content_for_each_role_guards_only_that_projection(self):
        f=bundle()
        for role,content,label in ((ROLES[0],'commercial_grant_content','commercial-grant'),(ROLES[1],'issuer_status_content','issuer-status')):
            raws={k:v for k,v in f['handling_raws'].items() if k!=role}
            out=read(f,projection_handling_contents=raws,**{content:b'not-json'})
            self.assertEqual(out.reason,'missing-'+label+'-handling-content')

    def test_missing_expectation_does_not_build_it_from_body(self):
        f=bundle()
        for role,content,label in ((ROLES[0],'commercial_grant_content','commercial-grant'),(ROLES[1],'issuer_status_content','issuer-status')):
            raws=[c.encode(v,HANDLING_EXPECTATION) for r,v in f['handling_expectations'].items() if r!=role]
            self.assertEqual(read(f,projection_handling_expectations=raws,**{content:b'not-json'}).reason,'missing-'+label+'-handling-expectation')

    def test_none_and_empty_content_map_are_absent_not_wildcards(self):
        f=bundle()
        for value in (None,{}):self.assertEqual(read(f,projection_handling_contents=value).reason,'missing-commercial-grant-handling-content')

    def test_native_bytes_digest_is_not_a_body_supplied_hash_or_other_ref(self):
        f=bundle();raws=dict(f['handling_raws']);v=copy.deepcopy(f['handling_bodies'][ROLES[0]]);v['reason']='changed'
        raws[ROLES[0]]=c.encode(v,HANDLING)
        with self.assertRaisesRegex(c.Rejection,'handling-content-reference-binding'):read(f,projection_handling_contents=raws)

    def test_expectation_ref_conflict_is_seen_before_missing_read_or_native(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v['requested'].update(digest=c.digest(b'wrong')))
        for args in ({'projection_reads':()},{'spawn_authorization_content':None}):
            with self.assertRaisesRegex(c.Rejection,'handling-expectation-reference-binding'):read(f,projection_handling_expectations=raws,**args)

    def test_expectation_query_hash_is_exact_and_checked_without_body(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v.update(read_query_digest=c.digest(b'wrong query')))
        with self.assertRaisesRegex(c.Rejection,'handling-expectation-query-binding'):read(f,projection_handling_expectations=raws,projection_handling_contents=None)

    def test_expectation_reader_lineage_and_purpose_match_original_context(self):
        f=bundle()
        for name in ('actor','purpose'):
            def change(v):
                if name=='actor':v['request']['actor']['lineage']['principal']['local_identity']='other'
                else:v['request']['purpose']='other'
            with self.assertRaisesRegex(c.Rejection,'handling-expectation-context-binding'):
                read(f,projection_handling_expectations=expected(f,ROLES[0],change),spawn_authorization_read=None)

    def test_basis_and_known_read_bind_each_access_dimension(self):
        f=bundle()
        for field in ('destination','environment'):
            raws=expected(f,ROLES[0],lambda v:v['request'][field].update(digest=c.digest(b'wrong scope')))
            with self.assertRaisesRegex(c.Rejection,'handling-scope-binding'):read(f,projection_handling_expectations=raws)

    def test_expected_source_coverage_not_hidden_by_absent_basis(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v['request']['coverage'][0]['source'].update(digest=c.digest(b'wrong source')))
        with self.assertRaisesRegex(c.Rejection,'handling-source-coverage-binding'):
            read(f,projection_handling_expectations=raws,projection_read_access_bases=())

    def test_native_scope_conflict_not_hidden_by_missing_expectation(self):
        f=select(bundle(),ROLES[0],lambda v:v['request'].update(purpose='wrong purpose'))
        with self.assertRaisesRegex(c.Rejection,'handling-scope-binding'):read(f,projection_handling_expectations=())

    def test_every_original_policy_idempotency_predecessor_known_dimension_matches(self):
        f=bundle()
        for field in ('policy','idempotency_identity','expected_current_predecessor'):
            def change(v):
                if field=='idempotency_identity':v['request'][field]='different-idempotency'
                elif field=='policy':v['request'][field]['identity']['local_identity']='different-policy'
                else:v['request'][field]['digest']=c.digest(b'different known source')
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'handling-request-expectation-binding'):
                read(f,projection_handling_expectations=expected(f,ROLES[0],change))

    def test_gap_in_one_field_does_not_hide_other_known_conflict(self):
        f=bundle()
        def change(v):v['request']['policy']=copy.deepcopy(GAP);v['request']['idempotency_identity']='wrong known idempotency'
        with self.assertRaisesRegex(c.Rejection,'handling-request-expectation-binding'):
            read(f,projection_handling_expectations=expected(f,ROLES[0],change))

    def test_each_required_original_knowledge_gap_guards_projection_bytes(self):
        f=bundle()
        for field in ('policy','expected_current_predecessor','coverage','destination','environment'):
            changed=select(f,ROLES[0],lambda v:v['request'].update({field:copy.deepcopy(GAP)}),same_request=True)
            self.assertEqual(read(changed,commercial_grant_content=b'not-json').reason,'commercial-grant-handling-required-input-gap')

    def test_independent_expectation_gap_is_not_filled_from_native(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v['request'].update(policy=copy.deepcopy(GAP)))
        self.assertEqual(read(f,projection_handling_expectations=raws,commercial_grant_content=b'not-json').reason,'commercial-grant-handling-required-input-gap')

    def test_classification_sequence_and_bound_output_order_are_preserved_not_sorted(self):
        f=bundle();self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        def change(v):v['request']['coverage'][0]['classifications'][0]['outputs'].reverse()
        with self.assertRaisesRegex(c.Rejection,'handling-request-expectation-binding'):
            read(f,projection_handling_expectations=expected(f,ROLES[0],change))

    def test_two_decision_order_comes_from_independent_policy_declaration(self):
        def add(v):
            items=v['request']['coverage'][0]['classifications'];other=copy.deepcopy(items[0])
            other['decision']['identity']['local_identity']='another-classification';items.append(other)
        f=select(bundle(),ROLES[0],add,same_request=True);self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        raws=expected(f,ROLES[0],lambda v:v['request']['coverage'][0]['classifications'].reverse())
        with self.assertRaisesRegex(c.Rejection,'handling-request-expectation-binding'):read(f,projection_handling_expectations=raws)

    def test_known_native_source_conflict_checks_expectation_without_basis_or_read(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v['request']['coverage'][0]['source']['identity'].update(local_identity='wrong-native-source'))
        with self.assertRaisesRegex(c.Rejection,'handling-native-source-binding'):
            read(f,projection_handling_expectations=raws,projection_read_access_bases=(),projection_read_queries=(),projection_reads=(),
                 projection_read_authorization_expectations=())

    def test_each_classification_reference_and_output_is_bound_to_independent_expectation(self):
        f=bundle()
        for field in ('decision','outputs'):
            def change(v):
                item=v['request']['coverage'][0]['classifications'][0]
                value=item['decision']['identity'] if field=='decision' else item['outputs'][0]
                value['local_identity']='different-original-binding'
            with self.assertRaisesRegex(c.Rejection,'handling-request-expectation-binding'):
                read(f,projection_handling_expectations=expected(f,ROLES[0],change))

    def test_empty_classifications_or_class_outputs_are_not_complete(self):
        value=bundle()['handling_bodies'][ROLES[0]]
        for field in ('classifications','outputs'):
            v=copy.deepcopy(value);item=v['request']['coverage'][0]
            if field=='classifications':item[field]=[]
            else:item['classifications'][0][field]=[]
            with self.assertRaises(c.Rejection):c.encode(v,HANDLING)

    def test_classification_or_output_gap_does_not_allow_projection_parse(self):
        f=bundle()
        for field in ('classifications','decision','outputs'):
            def change(v):
                item=v['request']['coverage'][0]
                if field=='classifications':item[field]=copy.deepcopy(GAP)
                else:item['classifications'][0][field]=copy.deepcopy(GAP)
            changed=select(f,ROLES[0],change,same_request=True)
            self.assertEqual(read(changed,commercial_grant_content=b'not-json').reason,'commercial-grant-handling-required-input-gap')

    def test_duplicate_classification_or_output_fails_without_sorting_it(self):
        value=bundle()['handling_bodies'][ROLES[0]]
        for field in ('classifications','outputs'):
            v=copy.deepcopy(value);item=v['request']['coverage'][0]
            seq=item[field] if field=='classifications' else item['classifications'][0][field];seq.append(copy.deepcopy(seq[0]))
            with self.assertRaisesRegex(c.Rejection,'handling-duplicate'):c.encode(v,HANDLING)

    def test_classification_owner_and_class_ref_type_are_not_labels(self):
        value=bundle()['handling_bodies'][ROLES[0]]
        for name in ('owner','type','output'):
            v=copy.deepcopy(value);item=v['request']['coverage'][0]['classifications'][0]
            if name=='owner':item['decision']['authority']='BP03 Authorization Authority'
            elif name=='type':item['decision']['type']=item['decision']['identity']['space']='fixture-class-label'
            else:item['outputs'][0]='full'
            with self.assertRaises(c.Rejection):c.encode(v,HANDLING)

    def test_all_four_predicate_categories_need_known_applicability_and_sources(self):
        f=bundle()
        for field in f['handling_bodies'][ROLES[0]]['request']['predicates']:
            changed=select(f,ROLES[0],lambda v:v['request']['predicates'].update({field:copy.deepcopy(GAP)}),same_request=True)
            self.assertEqual(read(changed,commercial_grant_content=b'not-json').reason,'commercial-grant-handling-required-input-gap')

    def test_required_predicate_cannot_be_empty_and_inapplicable_needs_no_sources(self):
        value=bundle()['handling_bodies'][ROLES[0]]
        for mode in ('required-empty','inapplicable-nonempty'):
            v=copy.deepcopy(value);p=v['request']['predicates']['privacy']
            if mode=='required-empty':p['sources']=[]
            else:p['applicability']='inapplicable'
            with self.assertRaisesRegex(c.Rejection,'handling-predicate-applicability'):c.encode(v,HANDLING)

    def test_explicit_inapplicable_rule_is_only_a_declaration_not_authority(self):
        def change(v):v['request']['predicates']['privacy'].update(applicability='inapplicable',sources=[])
        f=select(bundle(),ROLES[0],change,same_request=True);self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        f=select(f,ROLES[0],lambda v:v['request']['predicates']['privacy'].update(rule=copy.deepcopy(GAP)),same_request=True)
        self.assertEqual(read(f,commercial_grant_content=b'not-json').reason,'commercial-grant-handling-required-input-gap')

    def test_predicate_source_and_rule_have_independent_expected_bindings(self):
        f=bundle()
        for name in ('rule','sources'):
            def change(v):
                item=v['request']['predicates']['lifecycle'];ref=item[name] if name=='rule' else item[name][0];ref['identity']['local_identity']='different-original-predicate'
            with self.assertRaisesRegex(c.Rejection,'handling-request-expectation-binding'):
                read(f,projection_handling_expectations=expected(f,ROLES[0],change))

    def test_downstream_oad_grant_or_transport_cannot_be_handling_policy_or_predicate(self):
        value=bundle()['handling_bodies'][ROLES[0]]
        for kind in ('OperationAuthorizationDecision','AgentRunCapabilityGrant','ProjectionReadAccessBasis','ProjectionHandlingExpectation'):
            v=copy.deepcopy(value);v['request']['policy']=source(kind,'circular-source','BP03 Authorization Authority')
            with self.assertRaises(c.Rejection):c.encode(v,HANDLING)

    def test_predecessor_is_same_logical_decision_other_revision_never_null_absence(self):
        value=bundle()['handling_bodies'][ROLES[0]]
        for mode in ('null','same-version','other-identity'):
            v=copy.deepcopy(value)
            if mode=='null':v['request']['expected_current_predecessor']=None
            elif mode=='same-version':v['request']['expected_current_predecessor']['identity']['revision']=v['identity']['revision']
            else:v['request']['expected_current_predecessor']['identity']['local_identity']='other'
            with self.assertRaises(c.Rejection):c.encode(v,HANDLING)

    def test_declared_denial_and_unresolved_guard_payload_without_granting_permission(self):
        for status,outcome in (('denied','blocked'),('unresolved','unresolved')):
            f=select(bundle(),ROLES[0],lambda v:v.update(outcome=status))
            own_contents=dict(f['read_authorization_raws']);own_contents[ROLES[0]]=b'not-json'
            out=read(f,commercial_grant_content=b'not-json',projection_read_authorization_contents=own_contents)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),(outcome,'declared-commercial-grant-handling-'+status,'unverified_source_candidate'))

    def test_original_basis_or_read_guard_skips_handling_and_projection_body(self):
        f=bundle();bad={r:b'not-json' for r in ROLES}
        for args in ({'projection_read_access_bases':()},{'projection_reads':access(f,ROLES[0],'denied'),'projection_handling_contents':{ROLES[0]:b'not-json',ROLES[1]:f['handling_raws'][ROLES[1]]},'issuer_status_content':f['scraw']},{'spawn_authorization_read':None}):
            params=dict(projection_handling_contents=bad,commercial_grant_content=b'not-json',issuer_status_content=b'not-json');params.update(args)
            with patch.object(c,'decode',wraps=c.decode) as decode:read(f,**params)
            if 'projection_reads' not in args:self.assertFalse(any(x.args[1] in (HANDLING,*PROTECTED) for x in decode.call_args_list))
            else:
                self.assertEqual(sum(x.args[1]==HANDLING for x in decode.call_args_list),1)
                self.assertFalse(any(x.args[1]==c.commercial.CONTENT for x in decode.call_args_list))

    def test_missing_or_gapped_role_does_not_hide_other_complete_bad_content(self):
        f=bundle()
        for bad_field in ('handling','projection'):
            raws={ROLES[1]:b'not-json' if bad_field=='handling' else f['handling_raws'][ROLES[1]]}
            args={'issuer_status_content':b'not-json'} if bad_field=='projection' else {}
            with self.assertRaises(c.Rejection):read(f,projection_handling_contents=raws,**args)

    def test_shared_exact_handling_covers_both_roles_and_decodes_once(self):
        f=shared_handling(bundle('grandchild'))
        with patch.object(c,'decode',wraps=c.decode) as decode:self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        self.assertEqual(sum(x.args[1]==HANDLING for x in decode.call_args_list),1)
        self.assertEqual(f['projection_access_bases'][ROLES[0]]['handling'],f['projection_access_bases'][ROLES[1]]['handling'])

    def test_shared_handling_missing_second_source_cannot_cover_both_roles(self):
        f=shared_handling(bundle());v=f['handling_bodies'][ROLES[0]];v['request']['coverage'].pop()
        raw=c.encode(v,HANDLING);ref=c.native.content_reference(v,raw,c)
        for role in ROLES:
            f['handling_raws'][role]=raw;f['projection_access_bases'][role]['handling']=copy.deepcopy(ref)
            f['handling_expectations'][role].update(requested=copy.deepcopy(ref),request=copy.deepcopy(v['request']))
        f['projection_access_raws']=[c.encode(x,ACCESS) for x in f['projection_access_bases'].values()]
        f['handling_expectation_raws']=[c.encode(x,HANDLING_EXPECTATION) for x in f['handling_expectations'].values()]
        with self.assertRaisesRegex(c.Rejection,'source-coverage-binding'):read(f)

    def test_two_role_original_source_version_fork_rejects(self):
        f=bundle();first=f['handling_expectations'][ROLES[0]]['request']['policy']
        def change(v):v['request']['policy']=copy.deepcopy(first);v['request']['policy']['digest']=c.digest(b'forked policy')
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):
            read(f,projection_handling_expectations=expected(f,ROLES[1],change),projection_handling_contents=None)

    def test_same_classification_ref_cannot_declare_different_outputs_across_coverage(self):
        f=shared_handling(bundle());v=copy.deepcopy(f['handling_bodies'][ROLES[0]])
        first,second=v['request']['coverage'];second['classifications']=copy.deepcopy(first['classifications'])
        second['classifications'][0]['outputs'].reverse()
        with self.assertRaisesRegex(c.Rejection,'handling-classification-output-conflict'):c.encode(v,HANDLING)

    def test_same_classification_output_conflict_across_roles_precedes_missing_body(self):
        f=bundle();values=copy.deepcopy(f['handling_expectations'])
        first=values[ROLES[0]]['request']['coverage'][0]['classifications'][0]
        second=values[ROLES[1]]['request']['coverage'][0]['classifications'][0]
        second['decision']=copy.deepcopy(first['decision']);second['outputs'].reverse()
        raws=[c.encode(v,HANDLING_EXPECTATION) for v in values.values()]
        with self.assertRaisesRegex(c.Rejection,'handling-classification-output-conflict'):
            read(f,projection_handling_expectations=raws,projection_handling_contents=None)

    def test_first_output_gap_cannot_hide_two_other_known_classification_bindings(self):
        f=bundle();values=copy.deepcopy(f['handling_expectations'])
        first=values[ROLES[0]]['request']['coverage'][0]['classifications'][0]
        extra=copy.deepcopy(values[ROLES[1]]['request']['coverage'][0]);extra['classifications']=[copy.deepcopy(first)]
        values[ROLES[0]]['request']['coverage'].append(extra);first['outputs']=copy.deepcopy(GAP)
        second=values[ROLES[1]]['request']['coverage'][0]['classifications'][0]
        second['decision']=copy.deepcopy(first['decision']);second['outputs'].reverse()
        raws=[c.encode(v,HANDLING_EXPECTATION) for v in values.values()]
        with self.assertRaisesRegex(c.Rejection,'handling-classification-output-conflict'):
            read(f,projection_handling_expectations=raws,projection_handling_contents=None)

    def test_shared_handling_expectations_cannot_conflict_before_missing_body(self):
        f=shared_handling(bundle())
        raws=expected(f,ROLES[0],lambda v:v['request'].update(idempotency_identity='different-shared-request'))
        with self.assertRaisesRegex(c.Rejection,'handling-shared-expectation-binding'):
            read(f,projection_handling_expectations=raws,projection_handling_contents=None)

    def test_known_native_inventory_fork_not_hidden_by_unrelated_native_gap(self):
        f=select_oad(bundle(),lambda v:v['request']['sources'].update(capability_profile=copy.deepcopy(GAP)))
        ref=copy.deepcopy(f['ac']['request']['sources']['policy_inputs'][0]);ref['digest']=c.digest(b'forked native policy')
        raws=expected(f,ROLES[0],lambda v:v['request'].update(policy=ref))
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):
            read(f,projection_handling_expectations=raws,projection_handling_contents=None)

    def test_sixteen_separate_carriers_decode_once_no_current_cache(self):
        f=bundle()
        with patch.object(c,'decode',wraps=c.decode) as decode:self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        for kind in (HANDLING,HANDLING_EXPECTATION):self.assertEqual(sum(x.args[1]==kind for x in decode.call_args_list),2)
        self.assertEqual(read(f,projection_handling_contents=None).reason,'missing-commercial-grant-handling-content')

    def test_native_canonical_nfc_size_and_no_schema_selection(self):
        f=bundle();raw=f['handling_raws'][ROLES[0]]
        for bad in (b' '+raw,b' '*65537):
            raws=dict(f['handling_raws']);raws[ROLES[0]]=bad
            with self.assertRaises(c.Rejection):read(f,projection_handling_contents=raws)
        for field in ('reason','$schema'):
            v=copy.deepcopy(f['handling_bodies'][ROLES[0]]);v[field]='e\u0301' if field=='reason' else 'https://invalid.example/schema'
            with self.assertRaises(c.Rejection):c.encode(v,HANDLING)
