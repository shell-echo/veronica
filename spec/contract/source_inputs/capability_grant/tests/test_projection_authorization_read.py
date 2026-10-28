"""Independent OAD source-read reports are knowledge, never current authority."""
import copy
import unittest
from unittest.mock import patch
from fixtures import c, source
from projection_read_fixtures import AUTHORIZATION_READ_QUERY as QUERY, AUTHORIZATION_READ_REPORT as REPORT
from test_issuer_status import bundle, read, GAP
from test_commercial_projection_read import ROLES
from test_projection_read_authorization import select
from test_grant_values import bundle as initial_bundle, expectation as initial_expectation


def queries(f, role, change):
    values=copy.deepcopy(f['authorization_read_queries']);change(values[role])
    return [c.encode(v,QUERY) for v in values.values()]


def reports(f, role, change):
    values=copy.deepcopy(f['authorization_read_reports']);change(values[role])
    value=values[role]
    if value['cut'] is not None:
        value['cut'].update(role=role,requested=copy.deepcopy(value['requested']),
                            scope_digest=c.read_authorization.read_scope_digest(value,c))
    return [c.encode(v,REPORT) for v in values.values()]


def negative(v, access='reported_allowed', current='unknown'):
    v.update(read_access=access,currentness=current,cut=None)


class ProjectionAuthorizationReadTests(unittest.TestCase):
    def test_child_and_grandchild_complete_reports_still_unverified(self):
        for kind in ('child','grandchild'):
            out=read(bundle(kind))
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved',c.commercial.STATUS_FINAL,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            for name in ('authenticated','authorized','usable','current'):self.assertNotIn(name,out.__dict__)

    def test_both_carriers_required_closed_without_permission_head_key_or_outcome(self):
        f=bundle()
        for kind,value in ((QUERY,f['authorization_read_queries'][ROLES[0]]),(REPORT,f['authorization_read_reports'][ROLES[0]])):
            for name in (*value,'head','key','outcome','authenticated','authorization','actual_current'):
                v=copy.deepcopy(value)
                if name in v:del v[name]
                else:v[name]=True
                with self.subTest(kind=kind,name=name),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_exact_bp03_owner_version_and_read_operation(self):
        value=bundle()['authorization_read_queries'][ROLES[0]]
        for field in ('authority','operation','requested_owner','requested_type','revision'):
            v=copy.deepcopy(value)
            if field=='revision':del v['requested']['identity']['revision']
            elif field=='requested_owner':v['requested']['authority']='Data Handling Authority'
            elif field=='requested_type':v['requested']=source('AgentRun','not-an-oad','BP01 Execution Authority')
            else:v[field]='wrong'
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(v,QUERY)

    def test_projection_role_single_target_and_handling_type(self):
        value=bundle()['authorization_read_queries'][ROLES[0]]
        for field,bad in (('projection',[value['projection']]),('projection',bundle()['authorization_read_queries'][ROLES[1]]['projection']),
                          ('handling',value['requested'])):
            v=copy.deepcopy(value);v[field]=copy.deepcopy(bad)
            with self.assertRaises(c.Rejection):c.encode(v,QUERY)

    def test_canonical_unicode_and_size_limits(self):
        f=bundle();raw=f['authorization_read_query_raws'][0]
        for bad in (b' '+raw,raw+b'\n',b' '*65537):
            with self.assertRaises(c.Rejection):c.decode(bad,QUERY)
        v=copy.deepcopy(f['authorization_read_queries'][ROLES[0]]);v['context']['purpose']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(v,QUERY)

    def test_bounded_bytes_sets_and_duplicate_roles(self):
        f=bundle()
        for arg,raws in (('projection_authorization_read_queries',f['authorization_read_query_raws']),('projection_authorization_reads',f['authorization_read_raws'])):
            for bad in (None,b'bytes',['source.json'],raws+[raws[0]],[b' '*65537]*2):
                with self.subTest(arg=arg),self.assertRaises(c.Rejection):read(f,**{arg:bad})
            with self.assertRaisesRegex(c.Rejection,'duplicate-projection-read-role'):read(f,**{arg:[raws[0],raws[0]]})

    def test_nonapplicable_initial_owner_rejects_new_carriers(self):
        q,r,_,raws=initial_bundle('workorder');f=bundle()
        args=dict(source_contents=raws,value_expectations=[c.encode(initial_expectation(q),'GrantValueExpectation')])
        for k,v in (('projection_authorization_read_queries',f['authorization_read_query_raws']),('projection_authorization_reads',f['authorization_read_raws'])):
            with self.assertRaisesRegex(c.Rejection,'unexpected-authorization-native-input'):
                c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),**args,**{k:v})

    def test_missing_each_query_stops_that_oad_and_projection(self):
        f=bundle()
        for role,label in zip(ROLES,('commercial-grant','issuer-status')):
            raws=[c.encode(v,QUERY) for r,v in f['authorization_read_queries'].items() if r!=role]
            bad=dict(f['read_authorization_raws']);bad[role]=b'not-json'
            out=read(f,projection_authorization_read_queries=raws,projection_read_authorization_contents=bad)
            self.assertEqual(out.reason,'missing-'+label+'-read-authorization-read-query')

    def test_missing_each_report_stops_that_oad_and_projection(self):
        f=bundle()
        for role,label in zip(ROLES,('commercial-grant','issuer-status')):
            raws=[c.encode(v,REPORT) for r,v in f['authorization_read_reports'].items() if r!=role]
            bad=dict(f['read_authorization_raws']);bad[role]=b'not-json'
            out=read(f,projection_authorization_reads=raws,projection_read_authorization_contents=bad)
            self.assertEqual(out.reason,'missing-'+label+'-read-authorization-current-read')

    def test_report_does_not_generate_query_or_expectation(self):
        f=bundle()
        self.assertEqual(read(f,projection_authorization_read_queries=()).reason,'missing-commercial-grant-read-authorization-read-query')
        self.assertEqual(read(f,projection_read_authorization_expectations=()).reason,'missing-commercial-grant-read-authorization-expectation')

    def test_denied_and_noncurrent_are_only_local_blocking_knowledge(self):
        f=bundle()
        for role,label in zip(ROLES,('commercial-grant','issuer-status')):
            for access,current,suffix in (('denied','unknown','read-denied'),('reported_allowed','reported_noncurrent','noncurrent')):
                def change(v):
                    if access=='denied':negative(v,access,current)
                    else:v['currentness']=current
                bad=dict(f['read_authorization_raws']);bad[role]=b'bad'
                out=read(f,projection_authorization_reads=reports(f,role,change),projection_read_authorization_contents=bad)
                self.assertEqual((out.wire_outcome,out.reason,out.assurance),('blocked','reported-'+label+'-read-authorization-'+suffix,'unverified_source_candidate'))
                self.assertEqual(out.remaining_proofs,c.UNPROVEN)

    def test_unknown_access_and_all_nonpositive_current_states_guard_parser(self):
        f=bundle();bad={r:b'bad' for r in ROLES}
        for state in ('unknown','unavailable','damaged','conflicting'):
            for role,label in zip(ROLES,('commercial-grant','issuer-status')):
                contents=dict(f['read_authorization_raws']);contents[role]=b'bad'
                out=read(f,projection_authorization_reads=reports(f,role,lambda v:negative(v,current=state)),projection_read_authorization_contents=contents)
                self.assertEqual(out.reason,label+'-read-authorization-current-knowledge-incomplete')
        bad=dict(f['read_authorization_raws']);bad[ROLES[0]]=b'bad'
        out=read(f,projection_authorization_reads=reports(f,ROLES[0],lambda v:negative(v,access='unknown')),projection_read_authorization_contents=bad)
        self.assertEqual(out.reason,'commercial-grant-read-authorization-read-access-unknown')

    def test_explicit_gap_and_handling_gap_do_not_become_wildcards(self):
        f=bundle()
        self.assertEqual(read(f,projection_authorization_reads=reports(f,ROLES[0],lambda v:v.update(gaps=['original source unavailable']))).reason,'commercial-grant-read-authorization-read-source-gap')
        q=copy.deepcopy(f['authorization_read_queries'][ROLES[0]]);q['handling']=copy.deepcopy(GAP);raw=c.encode(q,QUERY)
        r=copy.deepcopy(f['authorization_read_reports'][ROLES[0]]);r.update(handling=copy.deepcopy(GAP),request_digest=c.digest(raw));r['cut']['scope_digest']=c.read_authorization.read_scope_digest(q,c)
        self.assertEqual(read(f,projection_authorization_read_queries=[raw,f['authorization_read_query_raws'][1]],projection_authorization_reads=[c.encode(r,REPORT),f['authorization_read_raws'][1]]).reason,'commercial-grant-read-authorization-read-source-gap')

    def test_observation_cut_binds_all_fields_and_has_no_native_source_cut(self):
        value=bundle()['authorization_read_reports'][ROLES[0]]
        for field in (*value['cut'],'head','key','source_cut'):
            v=copy.deepcopy(value)
            if field in v['cut']:del v['cut'][field]
            else:v['cut'][field]={}
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(v,REPORT)
        for field in ('scope_digest','requested','role'):
            v=copy.deepcopy(value)
            if field=='scope_digest':v['cut'][field]=c.digest(b'wrong scope')
            elif field=='role':v['cut'][field]=ROLES[1]
            else:v['cut'][field]['identity']['local_identity']='other-original-ref'
            with self.assertRaisesRegex(c.Rejection,'read-authorization-read-cut-binding'):c.encode(v,REPORT)

    def test_access_and_current_cut_constraints(self):
        value=bundle()['authorization_read_reports'][ROLES[0]]
        for current in ('reported_current','reported_noncurrent'):
            v=copy.deepcopy(value);v.update(currentness=current,cut=None)
            with self.assertRaisesRegex(c.Rejection,'read-authorization-read-current-cut-required'):c.encode(v,REPORT)
        for access in ('denied','unknown'):
            v=copy.deepcopy(value);v.update(read_access=access,currentness='unknown')
            with self.assertRaisesRegex(c.Rejection,'read-authorization-read-cut-without-access'):c.encode(v,REPORT)

    def test_gaps_deterministic_unique_and_bounded(self):
        value=bundle()['authorization_read_reports'][ROLES[0]]
        for gaps in (['z','a'],['a','a'],['x']*17):
            v=copy.deepcopy(value);v['gaps']=gaps
            with self.assertRaises(c.Rejection):c.encode(v,REPORT)

    def test_outer_query_digest_and_context_before_missing_native(self):
        f=bundle()
        for field in ('grant_request_digest','context'):
            def change(v):
                if field=='context':v[field]['purpose']='other purpose'
                else:v[field]=c.digest(b'wrong request')
            with self.assertRaises(c.Rejection):read(f,projection_authorization_read_queries=queries(f,ROLES[0],change),spawn_authorization_content=None)

    def test_parent_scope_and_declared_grants_are_not_future_child_inputs(self):
        f=bundle('grandchild')
        for field in ('workorder','agent_run','grants'):
            def change(v):
                if field=='grants':v[field][-1]['grant']['digest']=c.digest(b'other parent grant')
                else:v[field]['local_identity']='other'
            with self.assertRaises(c.Rejection):read(f,projection_authorization_read_queries=queries(f,ROLES[0],change),projection_authorization_reads=())

    def test_exact_final_reference_before_missing_partner_or_gap(self):
        f=bundle()
        for arg in ('projection_authorization_read_queries','projection_authorization_reads'):
            raw=(queries if arg.endswith('queries') else reports)(f,ROLES[0],lambda v:v['requested'].update(digest=c.digest(b'wrong decision')))
            with self.assertRaises(c.Rejection):read(f,**{arg:raw},projection_read_authorization_contents=None)

    def test_spawn_oad_does_not_substitute_when_expectation_and_basis_are_missing(self):
        f=bundle();raws=queries(f,ROLES[0],lambda v:v.update(requested=copy.deepcopy(f['e']['requested'])))
        with self.assertRaisesRegex(c.Rejection,'read-authorization-read-spawn-substitution'):
            read(f,projection_authorization_read_queries=raws,projection_read_authorization_expectations=(),projection_read_access_bases=())

    def test_projection_query_request_and_handling_independently_bound(self):
        f=bundle()
        for field in ('projection_read_query_digest','operation_request_digest','projection','handling'):
            def change(v):
                if field.endswith('digest'):v[field]=c.digest(b'wrong independent selection')
                else:v[field]['identity']['local_identity']='other-original'
            with self.assertRaises(c.Rejection):read(f,projection_authorization_read_queries=queries(f,ROLES[0],change),projection_authorization_reads=())

    def test_report_query_digest_checked_even_when_scopes_match(self):
        f=bundle()
        with self.assertRaisesRegex(c.Rejection,'read-authorization-read-request-binding'):
            read(f,projection_authorization_reads=reports(f,ROLES[0],lambda v:v.update(request_digest=c.digest(b'other bytes'))))

    def test_known_bad_report_not_hidden_by_missing_query_or_other_role(self):
        f=bundle();raws=reports(f,ROLES[1],lambda v:v.update(grant_request_digest=c.digest(b'wrong')))
        with self.assertRaisesRegex(c.Rejection,'read-authorization-read-grant-query-binding'):
            read(f,projection_authorization_read_queries=(),projection_authorization_reads=raws)

    def test_independent_projection_and_handling_known_without_other_read_carriers(self):
        f=bundle()
        for field in ('projection','handling'):
            raws=queries(f,ROLES[0],lambda v:v[field]['identity'].update(local_identity='another-original'))
            code='read-authorization-read-original-projection-binding' if field=='projection' else 'read-authorization-read-handling-binding'
            with self.assertRaisesRegex(c.Rejection,code):
                read(f,projection_authorization_read_queries=raws,projection_authorization_reads=(),projection_read_queries=(),
                     projection_reads=(),projection_read_access_bases=(),projection_read_authorization_expectations=(),spawn_authorization_content=None)

    def test_missing_one_role_does_not_hide_complete_other_bad_native(self):
        f=bundle();raws=[f['authorization_read_query_raws'][1]]
        bad=dict(f['read_authorization_raws']);bad[ROLES[1]]=b'not-json'
        with self.assertRaises(c.Rejection):read(f,projection_authorization_read_queries=raws,projection_read_authorization_contents=bad)

    def test_negative_report_stops_before_oad_and_projection_decode(self):
        f=bundle();raws=reports(f,ROLES[0],lambda v:negative(v,access='denied'))
        with patch.object(c,'decode',wraps=c.decode) as decode:
            out=read(f,projection_authorization_reads=raws)
        self.assertEqual(out.wire_outcome,'blocked')
        first=f['read_authorization_raws'][ROLES[0]]
        self.assertFalse(any(x.args[0]==first for x in decode.call_args_list))
        self.assertFalse(any(x.args[0]==f['cgraw'] for x in decode.call_args_list))

    def test_original_handling_guard_stops_own_read_payload(self):
        f=bundle()
        from test_projection_handling import select as select_handling
        f=select_handling(f,ROLES[0],lambda v:v.update(outcome='denied'))
        bad=dict(f['read_authorization_raws']);bad[ROLES[0]]=b'not-json'
        self.assertEqual(read(f,projection_read_authorization_contents=bad).reason,'declared-commercial-grant-handling-denied')

    def test_native_request_hash_is_checked_without_independent_expectation(self):
        f=select(bundle(),ROLES[0],lambda v:v['request'].update(idempotency_identity='new-original-request'),same_request=True)
        values=copy.deepcopy(f['authorization_read_queries']);values[ROLES[0]]['operation_request_digest']=c.digest(b'wrong original request')
        raws=[c.encode(v,QUERY) for v in values.values()]
        reports_values=copy.deepcopy(f['authorization_read_reports']);r=reports_values[ROLES[0]];r['operation_request_digest']=values[ROLES[0]]['operation_request_digest'];r['request_digest']=c.digest(raws[0]);r['cut']['scope_digest']=c.read_authorization.read_scope_digest(values[ROLES[0]],c)
        with self.assertRaisesRegex(c.Rejection,'read-authorization-read-native-request-binding'):
            read(f,projection_read_authorization_expectations=(),projection_authorization_read_queries=raws,projection_authorization_reads=[c.encode(v,REPORT) for v in reports_values.values()])

    def test_reversed_roles_no_winner_and_each_new_carrier_decoded_once(self):
        f=bundle()
        with patch.object(c,'decode',wraps=c.decode) as decode:
            out=read(f,projection_authorization_read_queries=list(reversed(f['authorization_read_query_raws'])),projection_authorization_reads=list(reversed(f['authorization_read_raws'])))
        self.assertEqual(out.reason,c.commercial.STATUS_FINAL)
        for kind in (QUERY,REPORT):self.assertEqual(sum(x.args[1]==kind for x in decode.call_args_list),2)

    def test_no_current_result_cache_and_independent_fixture_isolation(self):
        f=bundle();other=bundle();f['authorization_read_reports'][ROLES[0]]['gaps'].append('mutated')
        self.assertEqual(other['authorization_read_reports'][ROLES[0]]['gaps'],[])
        self.assertEqual(read(other).reason,c.commercial.STATUS_FINAL)
        self.assertEqual(read(other,projection_authorization_reads=reports(other,ROLES[0],lambda v:negative(v,access='denied'))).wire_outcome,'blocked')
        self.assertEqual(read(other).reason,c.commercial.STATUS_FINAL)

    def test_inspection_carriers_cannot_be_original_upstream_sources(self):
        f=bundle()
        for kind in (QUERY,REPORT):
            value=copy.deepcopy(f['read_authorization_bodies'][ROLES[0]])
            value['request']['sources']['actor_source']=source(kind,'not-original')
            with self.assertRaisesRegex(c.Rejection,'read-authorization-upstream-role'):c.encode(value,c.read_authorization.CONTENT)
