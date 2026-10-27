"""Synthetic original-owner read knowledge; not authenticated execution facts."""
import copy
import unittest
from unittest.mock import patch
import grant_read as c
from fixtures import unknown, reply
from test_spawn_proposal import spawn_bundle, BP01
from test_grant_proposal import initial_bundle
from test_grant_values import expectation

FINAL_REASON='parent-native-content-authentication-currentness-unproven'


def parent_bundle(kind='child', *, request_change=None, response_change=None, **spawn_changes):
    q,r,bodies,raws,p,raw,b,braw=spawn_bundle(kind,**spawn_changes)
    parent=bodies[-1]['direct_parent']
    expected=dict(type='AgentRun',authority=BP01,identity=dict(copy.deepcopy(parent),revision='current-7'),
                  digest=c.digest(b'fixture-independent-expected-parent-version'))
    key=dict(authority=BP01,domain='execution.workorder',lineage=copy.deepcopy(q['key']['lineage']),workorder=copy.deepcopy(q['key']['workorder']))
    query=dict(encoding='veronica-bp01-parent-read-query-jcs-v1',key=key,root=copy.deepcopy(bodies[-1]['root']),
               parent=copy.deepcopy(parent),requested=expected,context=copy.deepcopy(q['context']),
               grant_request_digest=c.digest(c.encode(q,'GrantReadQuery')),spawn_basis_digest=c.digest(braw),proposal_digest=c.digest(raw))
    if request_change:request_change(query)
    query_raw=c.encode(query,'ParentReadQuery')
    response={**copy.deepcopy({k:query[k] for k in c.parent_reader.SCOPE}),
              'encoding':'veronica-bp01-parent-read-candidate-jcs-v1','issuer':BP01,'request_digest':c.digest(query_raw),
              'read_access':'reported_allowed','status':'reported_current','head':copy.deepcopy(query['requested']),
              'reported_head_phase':'running','cut':dict(encoding='veronica-bp01-execution-current-cut-v1',authority=BP01,
                                                       key=copy.deepcopy(query['key']),token='fixture-bp01-own-cut'), 'gaps':[]}
    if response_change:response_change(response)
    return q,r,bodies,raws,p,raw,b,braw,query,query_raw,response,c.encode(response,'ParentReadCandidate')


def read(q,r,raws,proposal,basis,pquery,pread):
    return c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),source_contents=raws,
                    value_expectations=[c.encode(expectation(q),'GrantValueExpectation')],creation_proposal=proposal,
                    spawn_basis=basis,parent_read_query=pquery,parent_read=pread)


def reported_unknown(v,status='unknown',access='reported_allowed'):
    v.update(status=status,read_access=access,head=None,reported_head_phase=None)
    if access!='reported_allowed':v['cut']=None


class ParentReadTests(unittest.TestCase):
    def test_matching_owner_cut_ref_and_running_reports_never_prove_native_content(self):
        for kind in ('child','grandchild'):
            q,r,_,raws,_,raw,_,basis,pq,pqr,pr,prr=parent_bundle(kind)
            out=read(q,r,raws,raw,basis,pqr,prr)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved',FINAL_REASON,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            self.assertEqual(c.decode(pqr,'ParentReadQuery'),pq)
            self.assertEqual(c.decode(prr,'ParentReadCandidate'),pr)
            self.assertFalse(hasattr(c,'parent_ref'))
            self.assertNotIn('authorized',out.__dict__)

    def test_query_read_missing_inputs_do_not_get_synthesized(self):
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle()
        self.assertEqual(read(q,r,raws,raw,basis,None,None).reason,'missing-parent-read-query')
        self.assertEqual(read(q,r,raws,raw,basis,None,pr).reason,'missing-parent-read-query')
        self.assertEqual(read(q,r,raws,raw,basis,pq,None).reason,'missing-parent-current-read')

    def test_all_scope_fields_and_candidate_knowledge_fields_are_required_closed(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for kind,original in [('ParentReadQuery',pq),('ParentReadCandidate',pr)]:
            for field in [*original,'extra']:
                value=copy.deepcopy(original)
                if field=='extra':value[field]=True
                else:del value[field]
                with self.subTest(kind=kind,field=field),self.assertRaises(c.Rejection):c.encode(value,kind)

    def test_bp03_key_cut_or_issuer_cannot_report_bp01_currentness(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for fault in ('key-authority','key-domain','cut-authority','cut-encoding','issuer'):
            v=copy.deepcopy(pr)
            if fault=='key-authority':v['key']['authority']='BP03 Authorization Authority'
            elif fault=='key-domain':v['key']['domain']='capability-grant.workorder'
            elif fault=='cut-authority':v['cut']['authority']='BP03 Authorization Authority'
            elif fault=='cut-encoding':v['cut']['encoding']='veronica-bp03-grant-current-cut-v1'
            else:v['issuer']='BP03 Authorization Authority'
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ParentReadCandidate')

    def test_requested_parent_kind_owner_version_and_exact_target_are_required(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for kind,original in [('ParentReadQuery',pq),('ParentReadCandidate',pr)]:
            for fault in ('kind','owner','revision','target'):
                v=copy.deepcopy(original);ref=v['requested']
                if fault=='kind':ref['type']=ref['identity']['space']='WorkOrder'
                elif fault=='owner':ref['authority']='BP03 Authorization Authority'
                elif fault=='revision':del ref['identity']['revision']
                else:ref['identity']['local_identity']='other-parent'
                with self.subTest(kind=kind,fault=fault),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_parent_read_context_reader_lineage_matches_its_execution_key(self):
        *_,pq,pqr,_,_=parent_bundle();pq['context']['reader']['lineage']['tenant']['local_identity']='other'
        with self.assertRaisesRegex(c.Rejection,'parent-reader-lineage'):c.encode(pq,'ParentReadQuery')

    def test_full_product_lineage_and_workorder_are_bound_for_each_supplied_carrier(self):
        for carrier in ('query','response'):
            for field in ('business_application','client_application','tenant','principal','workorder'):
                def change(v):
                    if field=='workorder':v['key']['workorder']['local_identity']='other-wo'
                    else:
                        v['key']['lineage'][field]['local_identity']='other'
                        v['context']['reader']['lineage']=copy.deepcopy(v['key']['lineage'])
                    if 'cut' in v:v['cut']['key']=copy.deepcopy(v['key'])
                kwargs={'request_change':change} if carrier=='query' else {'response_change':change}
                q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(**kwargs)
                with self.subTest(carrier=carrier,field=field),self.assertRaisesRegex(c.Rejection,'parent-execution-key-binding'):
                    read(q,r,raws,raw,basis,pq if carrier=='query' else None,pr if carrier=='response' else None)

    def test_root_and_parent_scope_are_bound_without_other_read_carrier(self):
        for carrier in ('query','response'):
            for field in ('root','parent'):
                def change(v):
                    v[field]['local_identity']='other'
                    if field=='parent':
                        v['requested']['identity']['local_identity']='other'
                        if v.get('head') is not None:v['head']['identity']['local_identity']='other'
                kwargs={'request_change':change} if carrier=='query' else {'response_change':change}
                q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(**kwargs)
                with self.subTest(carrier=carrier,field=field),self.assertRaisesRegex(c.Rejection,'parent-read-target-binding'):
                    read(q,r,raws,raw,basis,pq if carrier=='query' else None,pr if carrier=='response' else None)

    def test_read_context_and_all_three_scope_digests_bind_every_provided_carrier(self):
        for carrier in ('query','response'):
            for field in ('purpose','request_id','consumer_request_digest','grant_request_digest','spawn_basis_digest','proposal_digest'):
                def change(v):
                    if field in v:v[field]=c.digest(b'other input')
                    else:v['context'][field]=c.digest(b'other context') if field.endswith('digest') else 'other'
                kwargs={'request_change':change} if carrier=='query' else {'response_change':change}
                q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(**kwargs)
                with self.subTest(carrier=carrier,field=field),self.assertRaises(c.Rejection):
                    read(q,r,raws,raw,basis,pq if carrier=='query' else None,pr if carrier=='response' else None)

    def test_response_query_digest_and_entire_scope_cannot_be_replayed(self):
        for field in ('request_digest','spawn_basis_digest'):
            def change(v):v[field]=c.digest(b'another request')
            q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(response_change=change)
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(q,r,raws,raw,basis,pq,pr)

    def test_requested_version_namespace_identity_and_digest_are_exact(self):
        for field in ('revision','namespace_owner','local_identity','digest'):
            def change(v):
                if field=='digest':v['requested']['digest']=c.digest(b'other version')
                else:v['requested']['identity'][field]='other'
                if field in ('namespace_owner','local_identity'):v['parent'][field]='other'
                if v.get('head') is not None:v['head']=copy.deepcopy(v['requested'])
            q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(request_change=change)
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(q,r,raws,raw,basis,pq,pr)

    def test_known_ref_mismatch_is_not_hidden_by_lineage_gap(self):
        def bodychange(b):b['sources']['lineage_inputs']={'gap':'unknown sources'}
        def querychange(v):v['requested']['identity']['revision']='other'
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(body_change=bodychange,request_change=querychange)
        with self.assertRaisesRegex(c.Rejection,'parent-requested-reference-binding'):read(q,r,raws,raw,basis,pq,pr)

    def test_source_membership_is_not_filled_from_the_current_read(self):
        def change(b):b['sources']['lineage_inputs']={'gap':'unknown original refs'}
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(body_change=change)
        self.assertEqual(read(q,r,raws,raw,basis,pq,pr).reason,'spawn-proposal-required-input-gap')

    def test_supplied_scope_mismatch_is_not_hidden_by_missing_spawn_basis_or_proposal(self):
        for missing in ('basis','proposal','both'):
            for carrier in ('query','response'):
                def change(v):v['grant_request_digest']=c.digest(b'wrong grant read')
                kwargs={'request_change':change} if carrier=='query' else {'response_change':change}
                q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(**kwargs)
                with self.subTest(missing=missing,carrier=carrier),self.assertRaisesRegex(c.Rejection,'parent-grant-request-binding'):
                    read(q,r,raws,None if missing in ('proposal','both') else raw,None if missing in ('basis','both') else basis,
                         pq if carrier=='query' else None,pr if carrier=='response' else None)

    def test_declared_proposal_digest_is_still_known_when_its_bytes_are_missing(self):
        def change(v):v['proposal_digest']=c.digest(b'other proposal')
        q,r,_,raws,_,_,_,basis,_,pq,_,pr=parent_bundle(request_change=change)
        with self.assertRaisesRegex(c.Rejection,'parent-declared-proposal-binding'):read(q,r,raws,None,basis,pq,pr)

    def test_parent_scope_pair_conflict_is_not_hidden_by_missing_basis_bytes(self):
        def change(v):v['spawn_basis_digest']=c.digest(b'other basis')
        q,r,_,raws,_,raw,_,_,_,pq,_,pr=parent_bundle(response_change=change)
        with self.assertRaisesRegex(c.Rejection,'parent-read-scope-binding'):read(q,r,raws,raw,None,pq,pr)

    def test_valid_partial_spawn_context_remains_missing_and_does_not_apply_negatives(self):
        def deny(v):reported_unknown(v,access='denied')
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(response_change=deny)
        for missing in ('basis','proposal','both'):
            out=read(q,r,raws,None if missing in ('proposal','both') else raw,None if missing in ('basis','both') else basis,pq,pr)
            self.assertEqual(out.wire_outcome,'unresolved')
            self.assertEqual(out.reason,'missing-spawn-basis' if missing in ('basis','both') else 'missing-creation-proposal')

    def test_known_reported_denied_or_noncurrent_blocks_only_local_candidate(self):
        for fault in ('denied','noncurrent'):
            def change(v):
                if fault=='denied':reported_unknown(v,access='denied')
                else:v['status']='reported_noncurrent';v['head']['identity']['revision']='other'
            q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(response_change=change)
            out=read(q,r,raws,raw,basis,pq,pr)
            self.assertEqual((out.wire_outcome,out.reason),('blocked','reported-parent-read-denied' if fault=='denied' else 'reported-parent-noncurrent'))
            self.assertEqual(out.assurance,'unverified_source_candidate');self.assertEqual(out.remaining_proofs,c.UNPROVEN)

    def test_unrelated_negative_is_rejected_before_becoming_a_local_block(self):
        def change(v):
            reported_unknown(v,access='denied');v['grant_request_digest']=c.digest(b'unrelated consumer')
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(response_change=change)
        with self.assertRaisesRegex(c.Rejection,'parent-grant-request-binding'):read(q,r,raws,raw,basis,pq,pr)

    def test_known_not_running_phases_block_but_do_not_create_terminal_facts(self):
        for phase in ('ready','waiting','suspending','suspended','stopping','closed'):
            def change(v):v['reported_head_phase']=phase
            q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(response_change=change)
            out=read(q,r,raws,raw,basis,pq,pr)
            with self.subTest(phase=phase):
                self.assertEqual((out.wire_outcome,out.reason),('blocked','reported-parent-not-running'))
                self.assertEqual(out.remaining_proofs,c.UNPROVEN)

    def test_unknown_access_status_phase_and_source_gaps_remain_unresolved(self):
        for status in ('unknown','unavailable','damaged','multiply_current'):
            def change(v):reported_unknown(v,status=status)
            q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(response_change=change)
            self.assertEqual(read(q,r,raws,raw,basis,pq,pr).reason,'parent-current-knowledge-incomplete')
        for fault,reason in [('access','parent-read-access-unknown'),('phase','parent-phase-unknown'),('gap','parent-read-source-gap')]:
            def change(v):
                if fault=='access':reported_unknown(v,access='unknown')
                elif fault=='phase':v['reported_head_phase']=None
                else:v['gaps']=['original source gap']
            q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(response_change=change)
            with self.subTest(fault=fault):self.assertEqual(read(q,r,raws,raw,basis,pq,pr).reason,reason)

    def test_known_parent_negative_is_not_hidden_by_other_source_unknowns(self):
        def bchange(b):b['sources']['authorization_inputs']={'gap':'OAD source unknown'}
        def rchange(v):v['reported_head_phase']='stopping'
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(body_change=bchange,response_change=rchange)
        self.assertEqual(read(q,r,raws,raw,basis,pq,pr).wire_outcome,'blocked')

    def test_unknown_independent_parent_selection_never_uses_a_report_to_fill_it(self):
        def change(b):b['expected_parent_current']={'gap':'unknown selected parent version'}
        def deny(v):reported_unknown(v,access='denied')
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(basis_change=change,response_change=deny)
        out=read(q,r,raws,raw,basis,pq,pr)
        self.assertEqual((out.wire_outcome,out.reason),('unresolved','spawn-proposal-required-input-gap'))

    def test_current_and_noncurrent_head_status_must_match_the_exact_requested_ref(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for fault in ('current-other','noncurrent-same','same-version-digest','logical-switch','missing-head','missing-cut'):
            v=copy.deepcopy(pr)
            if fault=='current-other':v['head']['identity']['revision']='other'
            elif fault=='noncurrent-same':v['status']='reported_noncurrent'
            elif fault=='same-version-digest':v['status']='reported_noncurrent';v['head']['digest']=c.digest(b'fork')
            elif fault=='logical-switch':v['status']='reported_noncurrent';v['head']['identity']['local_identity']='other'
            elif fault=='missing-head':v['head']=None
            else:v['cut']=None
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ParentReadCandidate')

    def test_head_kind_owner_and_revision_are_not_accepted_from_unrelated_projection(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for fault in ('kind','owner','revision'):
            v=copy.deepcopy(pr)
            if fault=='kind':v['head']['type']=v['head']['identity']['space']='WorkOrder'
            elif fault=='owner':v['head']['authority']='BP03 Authorization Authority'
            else:del v['head']['identity']['revision']
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ParentReadCandidate')

    def test_unknown_or_multiple_heads_have_no_implicit_winner_or_phase(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for status in ('unknown','unavailable','damaged','multiply_current'):
            v=copy.deepcopy(pr);v['status']=status
            with self.subTest(status=status),self.assertRaisesRegex(c.Rejection,'parent-unknown-head-winner'):c.encode(v,'ParentReadCandidate')

    def test_denied_unknown_access_cannot_carry_cut_head_or_phase(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for access in ('denied','unknown'):
            for field in ('cut','head','reported_head_phase'):
                v=copy.deepcopy(pr);reported_unknown(v,access=access);v[field]=copy.deepcopy(pr[field])
                with self.subTest(access=access,field=field),self.assertRaises(c.Rejection):c.encode(v,'ParentReadCandidate')

    def test_cut_key_cannot_switch_workorder_or_product_lineage(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for field in ('workorder','tenant'):
            v=copy.deepcopy(pr)
            if field=='workorder':v['cut']['key']['workorder']['local_identity']='other'
            else:v['cut']['key']['lineage']['tenant']['local_identity']='other'
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'parent-cut-key-binding'):c.encode(v,'ParentReadCandidate')

    def test_unknown_current_may_retain_own_cut_without_claiming_phase(self):
        def change(v):reported_unknown(v)
        q,r,_,raws,_,raw,_,basis,_,pq,pr,prr=parent_bundle(response_change=change)
        self.assertIsNotNone(pr['cut']);self.assertIsNone(pr['head']);self.assertIsNone(pr['reported_head_phase'])
        self.assertEqual(read(q,r,raws,raw,basis,pq,prr).reason,'parent-current-knowledge-incomplete')

    def test_no_framework_phase_alias_extra_authority_or_native_content_flag(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for fault in ('phase','authenticated','native_content_verified','authorized'):
            v=copy.deepcopy(pr)
            if fault=='phase':v['reported_head_phase']='active'
            else:v[fault]=True
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ParentReadCandidate')

    def test_gap_list_is_bounded_sorted_and_unique(self):
        *_,pq,pqr,pr,prr=parent_bundle()
        for gaps in (['z','a'],['same','same'],['g']*17):
            v=copy.deepcopy(pr);v['gaps']=gaps
            with self.subTest(gaps=gaps),self.assertRaises(c.Rejection):c.encode(v,'ParentReadCandidate')

    def test_original_grant_read_negative_unknown_content_value_guards_still_precede_parent(self):
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle()
        denied=unknown(q,access='denied');old=copy.deepcopy(r)
        old['observations'][-1]['status']='reported_noncurrent';old['observations'][-1]['head']['identity']['revision']='other'
        with patch.object(c.parent_reader,'bind',side_effect=AssertionError('must not inspect parent read')):
            for response in (denied,old,unknown(q)):
                read(q,response,raws,raw,basis,b'malformed',b'malformed')
            self.assertEqual(read(q,r,[],raw,basis,pq,pr).reason,'missing-grant-content')
            out=c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),source_contents=raws,creation_proposal=raw,spawn_basis=basis,parent_read_query=pq,parent_read=pr)
            self.assertEqual(out.reason,'missing-value-expectation')

    def test_initial_and_unsupported_child_stages_reject_unconsumed_parent_inputs(self):
        q,r,_,raws,_,raw=initial_bundle()
        with self.assertRaisesRegex(c.Rejection,'unexpected-parent-read-input'):
            read(q,r,raws,raw,None,b'malformed',None)
        def change(b):
            from fixtures import grant
            b['derivation']=dict(comparison='expected_predecessor',predecessor=grant(b['type'],b['identity']['local_identity'],'older'))
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle(body_change=change)
        with self.assertRaisesRegex(c.Rejection,'unexpected-parent-read-input'):read(q,r,raws,raw,basis,pq,pr)

    def test_strict_wire_bytes_nfc_canonical_duplicate_keys_and_size(self):
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle()
        for carrier in ('query','response'):
            good=pq if carrier=='query' else pr
            for bad in (good.decode(),{},good+b'\n',b'\xef\xbb\xbf'+good,b'x'*65537,b'{"encoding":1,"encoding":2}'):
                with self.subTest(carrier=carrier,type=type(bad)),self.assertRaises(c.Rejection):
                    read(q,r,raws,raw,basis,bad if carrier=='query' else pq,bad if carrier=='response' else pr)
        *_,query,pqr,_,_=parent_bundle();query['context']['purpose']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(query,'ParentReadQuery')

    def test_actual_combined_path_reuses_each_body_proposal_basis_and_parent_wire_once(self):
        q,r,_,raws,_,raw,_,basis,_,pq,_,pr=parent_bundle('grandchild')
        original=c.decode;calls=[]
        def counted(raw,kind):calls.append(kind);return original(raw,kind)
        with patch.object(c,'decode',side_effect=counted):out=read(q,r,raws[::-1],raw,basis,pq,pr)
        self.assertEqual(calls.count('GrantContent'),4)
        for kind in ('ExecutionCreationProposal','SpawnProposalBasis','ParentReadQuery','ParentReadCandidate'):self.assertEqual(calls.count(kind),1)
        self.assertEqual(out.reason,FINAL_REASON)
