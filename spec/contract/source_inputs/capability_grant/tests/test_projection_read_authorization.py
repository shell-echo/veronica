"""Single-target original OAD declarations; no real issuer, current reader or use."""
import copy
import unittest
from unittest.mock import patch
from fixtures import c, source
from projection_read_fixtures import ACCESS, READ_AUTHORIZATION as CONTENT, READ_AUTHORIZATION_EXPECTATION as EXPECTATION, shared_handling, install_authorization_reads
from test_issuer_status import bundle, read, GAP, select_oad
from test_commercial_projection_read import ROLES, PROTECTED, access
from test_grant_values import bundle as initial_bundle, expectation as initial_expectation


def expected(f, role, change):
    values=copy.deepcopy(f['read_authorization_expectations']);change(values[role])
    return [c.encode(v,EXPECTATION) for v in values.values()]


def select(f, role, change, *, same_request=False):
    """Explicit fixture selection; independently expected request stays fixed by default."""
    f=copy.deepcopy(f);value=f['read_authorization_bodies'][role];change(value)
    raw=c.encode(value,CONTENT);ref=c.native.content_reference(value,raw,c)
    f['read_authorization_raws'][role]=raw
    f['projection_access_bases'][role]['read_authorization']=copy.deepcopy(ref)
    f['read_authorization_expectations'][role]['requested']=copy.deepcopy(ref)
    if same_request:f['read_authorization_expectations'][role]['request']=copy.deepcopy(value['request'])
    f['projection_access_raws']=[c.encode(v,ACCESS) for v in f['projection_access_bases'].values()]
    f['read_authorization_expectation_raws']=[c.encode(v,EXPECTATION) for v in f['read_authorization_expectations'].values()]
    return install_authorization_reads(f)


class ProjectionReadAuthorizationTests(unittest.TestCase):
    def test_child_and_grandchild_remain_unverified_with_all_seven_proofs(self):
        for kind in ('child','grandchild'):
            f=bundle(kind);out=read(f)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved',c.commercial.STATUS_FINAL,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            for name in ('authorized','authenticated','usable','current'):self.assertNotIn(name,out.__dict__)

    def test_content_and_expectation_are_closed_required_without_key_head_or_permission(self):
        f=bundle()
        for kind,value in ((CONTENT,f['read_authorization_bodies'][ROLES[0]]),(EXPECTATION,f['read_authorization_expectations'][ROLES[0]])):
            for name in (*value,'key','head','current','authenticated','authorized','payload_digest'):
                v=copy.deepcopy(value)
                if name in v:del v[name]
                else:v[name]=True
                with self.subTest(kind=kind,name=name),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_request_fields_are_required_and_post_grant_hashes_are_not_native_fields(self):
        value=bundle()['read_authorization_bodies'][ROLES[0]]
        for name in (*value['request'],'read_query_digest','grant_request_digest','spawn_basis_digest','role','head','key','data_scope'):
            v=copy.deepcopy(value)
            if name in v['request']:del v['request'][name]
            else:v['request'][name]=c.digest(b'post-Grant inspection')
            with self.subTest(name=name),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_exact_bp03_kind_owner_identity_version(self):
        value=bundle()['read_authorization_bodies'][ROLES[0]]
        for name in ('type','authority','space','revision'):
            v=copy.deepcopy(value)
            if name=='space':v['identity']['space']='DataHandlingDecision'
            elif name=='revision':del v['identity']['revision']
            else:v[name]='wrong'
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_role_map_bytes_and_collection_limits(self):
        f=bundle()
        for bad in ([],b'bytes',{'unknown':b'{}'},{ROLES[0]:'source.json'},{ROLES[0]:b' '*65537}):
            with self.assertRaises(c.Rejection):read(f,projection_read_authorization_contents=bad)
        for bad in (None,b'bytes',[f['read_authorization_expectation_raws'][0]]*3,['source.json']):
            with self.assertRaises(c.Rejection):read(f,projection_read_authorization_expectations=bad)

    def test_duplicate_expectation_role_has_no_winner(self):
        f=bundle();raw=f['read_authorization_expectation_raws'][0]
        with self.assertRaisesRegex(c.Rejection,'duplicate-projection-read-role'):
            read(f,projection_read_authorization_expectations=[raw,raw])

    def test_initial_workorder_rejects_nonempty_read_oad_carriers(self):
        q,r,_,raws=initial_bundle('workorder');f=bundle()
        args=dict(source_contents=raws,value_expectations=[c.encode(initial_expectation(q),'GrantValueExpectation')])
        for changes in ({'projection_read_authorization_contents':{ROLES[0]:b'not-json'}},
                        {'projection_read_authorization_expectations':f['read_authorization_expectation_raws']}):
            with self.assertRaisesRegex(c.Rejection,'unexpected-authorization-native-input'):
                c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),**args,**changes)

    def test_missing_each_content_stops_only_its_projection_parser(self):
        f=bundle()
        for role,field,label in ((ROLES[0],'commercial_grant_content','commercial-grant'),(ROLES[1],'issuer_status_content','issuer-status')):
            raws={r:v for r,v in f['read_authorization_raws'].items() if r!=role}
            out=read(f,projection_read_authorization_contents=raws,**{field:b'not-json'})
            self.assertEqual(out.reason,'missing-'+label+'-read-authorization-content')

    def test_missing_each_expectation_is_not_built_from_native_content(self):
        f=bundle()
        for role,field,label in ((ROLES[0],'commercial_grant_content','commercial-grant'),(ROLES[1],'issuer_status_content','issuer-status')):
            raws=[c.encode(v,EXPECTATION) for r,v in f['read_authorization_expectations'].items() if r!=role]
            self.assertEqual(read(f,projection_read_authorization_expectations=raws,**{field:b'not-json'}).reason,'missing-'+label+'-read-authorization-expectation')

    def test_none_and_empty_map_mean_missing_not_a_wildcard(self):
        f=bundle()
        for value in (None,{}):self.assertEqual(read(f,projection_read_authorization_contents=value).reason,'missing-commercial-grant-read-authorization-content')

    def test_native_content_hash_cannot_be_borrowed_after_a_reason_change(self):
        f=bundle();v=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]]);v['reason']='changed'
        raws=dict(f['read_authorization_raws']);raws[ROLES[0]]=c.encode(v,CONTENT)
        with self.assertRaisesRegex(c.Rejection,'read-authorization-content-reference-binding'):
            read(f,projection_read_authorization_contents=raws)

    def test_expectation_exact_reference_is_checked_before_missing_read_partners(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v['requested'].update(digest=c.digest(b'wrong ref')))
        for args in ({'projection_reads':()},{'spawn_authorization_content':None}):
            with self.assertRaisesRegex(c.Rejection,'read-authorization-reference-binding'):
                read(f,projection_read_authorization_expectations=raws,**args)

    def test_expectation_query_digest_is_exact_even_without_content(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v.update(read_query_digest=c.digest(b'not the read query')))
        with self.assertRaisesRegex(c.Rejection,'read-authorization-query-binding'):
            read(f,projection_read_authorization_contents=None,projection_read_authorization_expectations=raws)

    def test_caller_reader_lineage_and_purpose_bind_before_missing_original_read(self):
        f=bundle()
        for field in ('actor','purpose'):
            def change(v):
                if field=='purpose':v['request'][field]='wrong purpose'
                else:
                    v['request'][field]['lineage']['principal']['local_identity']='other'
                    v['request']['lineage']=copy.deepcopy(v['request'][field]['lineage'])
            with self.assertRaisesRegex(c.Rejection,'read-authorization-context-binding'):
                read(f,projection_read_authorization_expectations=expected(f,ROLES[0],change),spawn_authorization_read=None)

    def test_operation_is_read_not_spawn_and_representation_is_explicit(self):
        value=bundle()['read_authorization_bodies'][ROLES[0]]
        for field,bad in (('operation','spawn'),('representation','metadata_only')):
            v=copy.deepcopy(value);v['request'][field]=bad
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_native_target_is_a_projection_ref_not_a_future_child_or_a_batch(self):
        value=bundle()['read_authorization_bodies'][ROLES[0]]
        for bad in (source('AgentRun','future','BP01 Execution Authority'),[value['request']['target']]):
            v=copy.deepcopy(value);v['request']['target']=bad
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_known_target_conflict_not_hidden_by_missing_body(self):
        f=bundle()
        def change(v):
            v['request']['target']['identity']['local_identity']='another-projection'
            v['request']['source_cut']['source']=copy.deepcopy(v['request']['target'])
        with self.assertRaisesRegex(c.Rejection,'read-authorization-target-binding'):
            read(f,projection_read_authorization_expectations=expected(f,ROLES[0],change),projection_read_authorization_contents=None)

    def test_gap_target_does_not_hide_a_known_source_cut_target_conflict(self):
        f=bundle()
        def change(v):v['request']['target']=copy.deepcopy(GAP);v['request']['source_cut']['source']['identity']['local_identity']='wrong known cut source'
        with self.assertRaisesRegex(c.Rejection,'read-authorization-source-cut-target-binding'):
            read(f,projection_read_authorization_expectations=expected(f,ROLES[0],change))

    def test_each_destination_and_environment_binding_is_independent(self):
        f=bundle()
        for field in ('destination','environment'):
            raws=expected(f,ROLES[0],lambda v:v['request'][field]['identity'].update(local_identity='another-'+field))
            with self.assertRaisesRegex(c.Rejection,'read-authorization-scope-binding'):read(f,projection_read_authorization_expectations=raws)

    def test_handling_reference_is_independent_and_keeps_its_original_owner(self):
        f=bundle()
        raws=expected(f,ROLES[0],lambda v:v['request']['handling']['identity'].update(local_identity='another-handling'))
        with self.assertRaisesRegex(c.Rejection,'read-authorization-handling-binding'):read(f,projection_read_authorization_expectations=raws)
        v=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]]);v['request']['handling']['authority']='BP03 Authorization Authority'
        with self.assertRaisesRegex(c.Rejection,'handling-reference-owner-version'):c.encode(v,CONTENT)

    def test_read_oad_cannot_substitute_the_original_parent_spawn_oad(self):
        f=bundle();values=copy.deepcopy(f['read_authorization_expectations']);v=values[ROLES[0]]
        v['requested']=copy.deepcopy(f['e']['requested']);v['request']['expected_current_predecessor']=copy.deepcopy(GAP)
        raws=[c.encode(x,EXPECTATION) for x in values.values()]
        with self.assertRaisesRegex(c.Rejection,'read-authorization-spawn-substitution'):
            read(f,projection_read_authorization_expectations=raws,projection_read_access_bases=())

    def test_existing_parent_run_and_workorder_bind_without_body(self):
        f=bundle()
        def change(v):v['request']['agent_run']['local_identity']='other-parent';v['request']['grants']=copy.deepcopy(GAP)
        with self.assertRaisesRegex(c.Rejection,'read-authorization-parent-binding'):
            read(f,projection_read_authorization_expectations=expected(f,ROLES[0],change),projection_read_authorization_contents=None)

    def test_parent_grant_chain_cannot_be_replaced_by_a_different_revision(self):
        f=bundle()
        def change(v):v['request']['grants'][-1]['grant']['identity']['revision']='different-upstream-revision'
        with self.assertRaisesRegex(c.Rejection,'read-authorization-upstream-grants-binding'):
            read(f,projection_read_authorization_expectations=expected(f,ROLES[0],change))

    def test_future_child_grant_is_not_an_upstream_read_authority(self):
        f=bundle()
        def change(v):v['request']['grants'][-1]['grant']=copy.deepcopy(f['q']['requested']['grant'])
        with self.assertRaisesRegex(c.Rejection,'read-authorization-upstream-grants-binding'):
            read(f,projection_read_authorization_expectations=expected(f,ROLES[0],change))

    def test_native_parent_mismatch_rejects_even_without_new_expectation(self):
        def change(v):
            v['request']['agent_run']['local_identity']='another-parent'
            v['request']['grants'][-1]['target']=copy.deepcopy(v['request']['agent_run'])
        f=select(bundle(),ROLES[0],change)
        with self.assertRaisesRegex(c.Rejection,'read-authorization-parent-binding'):
            read(f,projection_read_authorization_expectations=())

    def test_known_native_selection_conflict_survives_missing_read_and_basis(self):
        f=bundle()
        def change(v):
            v['request']['target']['identity']['local_identity']='other-native-selection'
            v['request']['source_cut']=copy.deepcopy(GAP)
        raws=expected(f,ROLES[0],change)
        with self.assertRaisesRegex(c.Rejection,'read-authorization-native-target-binding'):
            read(f,projection_read_authorization_expectations=raws,projection_reads=(),projection_read_queries=(),
                 projection_read_access_bases=(),projection_handling_expectations=(),
                 projection_authorization_read_queries=(),projection_authorization_reads=())

    def test_each_required_dimension_gap_stops_projection_parsing(self):
        f=bundle()
        for field in ('target','handling','source_cut','grants','expected_current_predecessor','payload_digest'):
            changed=select(f,ROLES[0],lambda v:v['request'].update({field:copy.deepcopy(GAP)}),same_request=True)
            self.assertEqual(read(changed,commercial_grant_content=b'not-json').reason,'commercial-grant-read-authorization-required-input-gap')

    def test_missing_original_source_group_is_not_a_wildcard(self):
        f=bundle()
        for field in f['read_authorization_bodies'][ROLES[0]]['request']['sources']:
            changed=select(f,ROLES[0],lambda v:v['request']['sources'].update({field:copy.deepcopy(GAP)}),same_request=True)
            self.assertEqual(read(changed,commercial_grant_content=b'not-json').reason,'commercial-grant-read-authorization-required-input-gap')

    def test_independent_expectation_gap_is_not_filled_from_a_complete_body(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v['request']['sources'].update(policy_inputs=copy.deepcopy(GAP)))
        self.assertEqual(read(f,projection_read_authorization_expectations=raws,commercial_grant_content=b'not-json').reason,
                         'commercial-grant-read-authorization-required-input-gap')

    def test_gap_in_one_request_field_does_not_hide_another_known_conflict(self):
        f=bundle()
        def change(v):v['request']['sources']['policy_inputs']=copy.deepcopy(GAP);v['request']['operation_boundary']='wrong known boundary'
        with self.assertRaisesRegex(c.Rejection,'read-authorization-request-expectation-binding'):
            read(f,projection_read_authorization_expectations=expected(f,ROLES[0],change))

    def test_source_cut_locator_is_bound_to_independent_original_declaration(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v['request']['source_cut'].update(locator=c.digest(b'wrong original cut')))
        with self.assertRaisesRegex(c.Rejection,'read-authorization-read-expectation-request-binding'):
            read(f,projection_read_authorization_expectations=raws,projection_read_authorization_contents=None)

    def test_native_source_cut_conflict_is_seen_without_expectation(self):
        f=select(bundle(),ROLES[0],lambda v:v['request']['source_cut'].update(locator=c.digest(b'wrong native cut')))
        with self.assertRaisesRegex(c.Rejection,'read-authorization-source-cut-binding'):read(f,projection_read_authorization_expectations=())

    def test_unselected_cut_encoding_stays_unknown_and_cannot_be_filled(self):
        f=select(bundle(),ROLES[0],lambda v:v['request']['source_cut'].update(encoding=None,locator=None),same_request=True)
        self.assertEqual(read(f,commercial_grant_content=b'not-json').reason,'commercial-grant-read-authorization-required-input-gap')

    def test_post_grant_observation_cut_is_not_an_original_read_operation_cut(self):
        f=bundle();v=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]])
        v['request']['source_cut']['encoding']='veronica-bp03-commercial-projection-read-cut-v1'
        with self.assertRaisesRegex(c.Rejection,'read-authorization-cut-encoding'):c.encode(v,CONTENT)

    def test_unknown_cut_in_expectation_is_not_filled_by_native_body(self):
        f=bundle();raws=expected(f,ROLES[0],lambda v:v['request']['source_cut'].update(encoding=None,locator=None))
        self.assertEqual(read(f,projection_read_authorization_expectations=raws,commercial_grant_content=b'not-json').reason,
                         'commercial-grant-read-authorization-required-input-gap')

    def test_original_payload_idempotency_and_boundary_are_independently_expected(self):
        f=bundle()
        for field in ('payload_digest','idempotency_identity','operation_boundary'):
            raws=expected(f,ROLES[0],lambda v:v['request'].update({field:c.digest(b'wrong payload') if field=='payload_digest' else 'different-original'}))
            with self.assertRaisesRegex(c.Rejection,'read-authorization-read-expectation-request-binding'):
                read(f,projection_read_authorization_expectations=raws)

    def test_time_and_use_are_typed_not_selected_by_source_encoding(self):
        f=bundle()
        for field,payload in (('time',dict(maximum_uses=1)),('use',dict(not_before='2026-01-01T00:00:00Z',not_after='2027-01-01T00:00:00Z'))):
            v=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]]);raw=c.common.canonical_json(payload)
            v['request']['bounds'][field].update(payload=raw.decode(),payload_digest=c.digest(raw))
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_time_calendar_order_and_use_integer_are_enforced(self):
        f=bundle()
        for name,payload in (('time',dict(not_before='2027-01-01T00:00:00Z',not_after='2026-01-01T00:00:00Z')),('use',dict(maximum_uses=True))):
            v=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]]);raw=c.common.canonical_json(payload)
            v['request']['bounds'][name].update(payload=raw.decode(),payload_digest=c.digest(raw))
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_bound_payload_hash_and_independent_value_are_both_checked(self):
        f=bundle();v=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]]);v['request']['bounds']['use']['payload_digest']=c.digest(b'wrong')
        with self.assertRaisesRegex(c.Rejection,'read-authorization-bound-digest'):c.encode(v,CONTENT)
        def change(v):
            raw=c.common.canonical_json(dict(maximum_uses=2));v['request']['bounds']['use'].update(payload=raw.decode(),payload_digest=c.digest(raw))
        with self.assertRaisesRegex(c.Rejection,'read-authorization-read-expectation-request-binding'):
            read(f,projection_read_authorization_expectations=expected(f,ROLES[0],change))

    def test_time_or_use_gap_has_no_clock_or_counter_fallback(self):
        f=bundle()
        for field in ('time','use'):
            changed=select(f,ROLES[0],lambda v:v['request']['bounds'].update({field:copy.deepcopy(GAP)}),same_request=True)
            self.assertEqual(read(changed,commercial_grant_content=b'not-json').reason,'commercial-grant-read-authorization-required-input-gap')

    def test_source_encoding_is_metadata_and_never_an_external_codec_selector(self):
        def change(v):v['request']['bounds']['time']['source_encoding']='https://invalid.example/codec'
        f=select(bundle(),ROLES[0],change,same_request=True)
        self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)

    def test_downstream_projection_grant_or_transport_is_not_an_auth_policy_source(self):
        f=bundle()
        for ref in (f['projection_access_bases'][ROLES[0]]['source'],f['q']['requested']['grant'],
                    source('ProjectionReadAccessBasis','transport'),source(CONTENT,'transport'),
                    f['projection_access_bases'][ROLES[0]]['read_authorization']):
            v=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]]);v['request']['sources']['authorization_inputs']=[copy.deepcopy(ref)]
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_predecessor_is_same_logical_oad_other_revision_never_grant_absence(self):
        value=bundle()['read_authorization_bodies'][ROLES[0]]
        for mode in ('null','same-version','other-identity'):
            v=copy.deepcopy(value)
            if mode=='null':v['request']['expected_current_predecessor']=None
            elif mode=='same-version':v['request']['expected_current_predecessor']['identity']['revision']=v['identity']['revision']
            else:v['request']['expected_current_predecessor']['identity']['local_identity']='other'
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_declared_denial_and_unresolved_stop_projection_bytes(self):
        for outcome,wire in (('denied','blocked'),('unresolved','unresolved')):
            f=select(bundle(),ROLES[0],lambda v:v.update(outcome=outcome))
            out=read(f,commercial_grant_content=b'not-json')
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),(wire,'declared-commercial-grant-read-authorization-'+outcome,'unverified_source_candidate'))

    def test_original_read_and_basis_and_handling_guards_precede_new_native_body(self):
        f=bundle();bad={r:b'not-json' for r in ROLES}
        for args in ({'spawn_authorization_read':None},{'projection_read_access_bases':()}, {'projection_handling_contents':None}):
            with patch.object(c,'decode',wraps=c.decode) as decode:
                read(f,projection_read_authorization_contents=bad,commercial_grant_content=b'not-json',issuer_status_content=b'not-json',**args)
            self.assertFalse(any(x.args[1] in (CONTENT,*PROTECTED) for x in decode.call_args_list))

    def test_one_role_denied_read_does_not_parse_its_new_body(self):
        f=bundle();raws=dict(f['read_authorization_raws']);raws[ROLES[0]]=b'not-json'
        with patch.object(c,'decode',wraps=c.decode) as decode:
            out=read(f,projection_reads=access(f,ROLES[0],'denied'),projection_read_authorization_contents=raws,commercial_grant_content=b'not-json')
        self.assertEqual(out.wire_outcome,'blocked')
        self.assertEqual(sum(x.args[1]==CONTENT for x in decode.call_args_list),1)

    def test_missing_role_does_not_hide_other_complete_bad_native_or_projection(self):
        f=bundle()
        for mode in ('native','projection'):
            raws={ROLES[1]:b'not-json' if mode=='native' else f['read_authorization_raws'][ROLES[1]]}
            args={'issuer_status_content':b'not-json'} if mode=='projection' else {}
            with self.assertRaises(c.Rejection):read(f,projection_read_authorization_contents=raws,**args)

    def test_same_read_oad_ref_without_native_or_expectation_is_unresolved_not_illegal(self):
        f=bundle();bases=copy.deepcopy(f['projection_access_bases']);bases[ROLES[1]]['read_authorization']=copy.deepcopy(bases[ROLES[0]]['read_authorization'])
        out=read(f,projection_read_access_bases=[c.encode(v,ACCESS) for v in bases.values()],projection_read_authorization_contents=None,
                 projection_read_authorization_expectations=(),projection_authorization_read_queries=(),projection_authorization_reads=())
        self.assertEqual(out.reason,'missing-commercial-grant-read-authorization-read-query')

    def test_one_single_target_oad_body_cannot_authorize_the_other_source(self):
        f=shared_handling(bundle());bases=copy.deepcopy(f['projection_access_bases']);bases[ROLES[1]]['read_authorization']=copy.deepcopy(bases[ROLES[0]]['read_authorization'])
        from projection_read_fixtures import AUTHORIZATION_READ_QUERY as RQ, AUTHORIZATION_READ_REPORT as RR
        q=f['authorization_read_queries'][ROLES[1]];q['requested']=copy.deepcopy(bases[ROLES[0]]['read_authorization'])
        q['operation_request_digest']=f['authorization_read_queries'][ROLES[0]]['operation_request_digest']
        r=f['authorization_read_reports'][ROLES[1]];r.update(requested=copy.deepcopy(q['requested']),operation_request_digest=q['operation_request_digest'],request_digest=c.digest(c.encode(q,RQ)))
        r['cut'].update(requested=copy.deepcopy(q['requested']),scope_digest=c.read_authorization.read_scope_digest(q,c))
        own_queries=[c.encode(v,RQ) for v in f['authorization_read_queries'].values()]
        own_reports=[c.encode(v,RR) for v in f['authorization_read_reports'].values()]
        with self.assertRaisesRegex(c.Rejection,'read-authorization-target-binding'):
            read(f,projection_read_access_bases=[c.encode(v,ACCESS) for v in bases.values()],projection_read_authorization_expectations=(),
                 projection_read_authorization_contents={r:f['read_authorization_raws'][ROLES[0]] for r in ROLES},
                 projection_authorization_read_queries=own_queries,projection_authorization_reads=own_reports)

    def test_shared_handling_remains_supported_by_two_exact_single_target_oads(self):
        f=shared_handling(bundle('grandchild'))
        self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        self.assertNotEqual(f['projection_access_bases'][ROLES[0]]['read_authorization'],f['projection_access_bases'][ROLES[1]]['read_authorization'])

    def test_known_native_inventory_fork_precedes_unrelated_native_gap(self):
        f=select_oad(bundle(),lambda v:v['request']['sources'].update(capability_profile=copy.deepcopy(GAP)))
        ref=copy.deepcopy(f['ac']['request']['sources']['policy_inputs'][0]);ref['digest']=c.digest(b'forked original policy')
        raws=expected(f,ROLES[0],lambda v:v['request']['sources'].update(policy_inputs=[ref]))
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):
            read(f,projection_read_authorization_expectations=raws,projection_read_authorization_contents=None,
                 projection_authorization_read_queries=(),projection_authorization_reads=())

    def test_original_projection_cut_expectation_conflict_precedes_new_oad_gap(self):
        f=select_oad(bundle(),lambda v:next(x for x in v['source_cuts'] if x['source']==v['request']['sources'][ROLES[0]]).update(encoding='wrong-original-cut-codec'))
        raws=expected(f,ROLES[0],lambda v:v['request'].update(source_cut=copy.deepcopy(GAP)))
        with self.assertRaisesRegex(c.Rejection,'commercial-original-cut-binding'):
            read(f,projection_read_authorization_expectations=raws,projection_read_authorization_contents=None)

    def test_each_new_carrier_decodes_once_and_current_knowledge_is_not_cached(self):
        f=bundle()
        with patch.object(c,'decode',wraps=c.decode) as decode:self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        for kind in (CONTENT,EXPECTATION):self.assertEqual(sum(x.args[1]==kind for x in decode.call_args_list),2)
        self.assertEqual(read(f,projection_read_authorization_contents=None).reason,'missing-commercial-grant-read-authorization-content')

    def test_canonical_nfc_size_and_wire_cannot_choose_schema(self):
        f=bundle();raw=f['read_authorization_raws'][ROLES[0]]
        for bad in (b' '+raw,b' '*65537):
            raws=dict(f['read_authorization_raws']);raws[ROLES[0]]=bad
            with self.assertRaises(c.Rejection):read(f,projection_read_authorization_contents=raws)
        for name in ('reason','$schema'):
            v=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]]);v[name]='e\u0301' if name=='reason' else 'https://invalid.example/schema'
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_post_grant_read_oad_wrapper_cannot_be_a_native_original_upstream(self):
        f=bundle();v=copy.deepcopy(f['ac']);v['request']['sources']['policy_inputs']=[source(CONTENT,'post-Grant-wrapper')]
        with self.assertRaisesRegex(c.Rejection,'authorization-native-transport-source'):c.encode(v,'SpawnAuthorizationContent')
