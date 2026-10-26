"""Final authorization candidates bind independently; no source or operation grants."""
import copy
import unittest
from unittest.mock import patch
import contract as c
from test_contract import identity,ref,reply,fixtures
from test_source_cut import source,environment,read_context
from test_declaration import bind
import handling_fixtures as h
import authorization_fixtures as f

class AuthorizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        q,r,d,raw=environment(source());ctx=read_context(q);basis=h.basis(q,ctx,q['required_sources'][0]);handling=h.decision(basis);current=h.current(basis,handling)
        request=f.request_for_source(q,ctx,q['required_sources'][0],c.handling_ref(c.encode(handling,'HandlingDecision')));decision=f.decision(request);read=f.current(request,decision)
        cls.complete=(q,r,d,raw,ctx,basis,handling,current,request,decision,read)

    def fixture(self):return list(copy.deepcopy(self.complete))

    def rebuild(self,args):
        args[9]=f.decision(args[8]);args[10]=f.current(args[8],args[9]);return args

    def assess(self,args,*,owner=True,handling=True,authorization=True):
        q,r,d,raw,ctx,b,hd,hr,request,decision,read=args
        return c.assess(c.encode(q,'Query'),None if r is None else c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),
            source_contents=(raw,),read_context_raw=ctx,source_reads=h.source_reads(q,d,ctx) if owner else (),
            handling_bases=(c.encode(b,'HandlingBasis'),) if handling else (),handling_decisions=(c.encode(hd,'HandlingDecision'),) if handling else (),handling_reads=(c.encode(hr,'HandlingReadCandidate'),) if handling else (),
            authorization_requests=(c.encode(request,'AuthorizationRequest'),) if authorization and request is not None else (),
            authorization_decisions=(c.encode(decision,'AuthorizationDecision'),) if authorization and decision is not None else (),
            authorization_reads=(c.encode(read,'AuthorizationReadCandidate'),) if authorization and read is not None else ())

    def no_parse(self,args,reason,wire='unresolved',**options):
        args=copy.deepcopy(args);args[3]=b'{}'
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):out=self.assess(args,**options)
        self.assertEqual(out.reason,reason);self.assertEqual(out.wire_outcome,wire);self.assertEqual(out.remaining_proofs,c.UNPROVEN)

    def test_matching_candidates_reach_only_unverified_native_validation(self):
        args=self.fixture();before=copy.deepcopy(args)
        with patch.object(c,'_source_contents',wraps=c._source_contents) as parser:out=self.assess(args)
        parser.assert_called_once();self.assertEqual(out.reason,'source-authentication-currentness-unproven');self.assertEqual(out.wire_outcome,'unresolved')
        self.assertEqual(out.assurance,'unverified_source_candidate');self.assertEqual(out.remaining_proofs,c.UNPROVEN);self.assertEqual(args,before)
        for name in ('authorized','authenticated','gate_passed','material_released'):self.assertFalse(hasattr(out,name))

    def test_missing_each_independent_authorization_input_precedes_parser(self):
        for index,reason in ((8,'missing-authorization-request'),(9,'missing-authorization-decision'),(10,'missing-authorization-current-read')):
            args=self.fixture();args[index]=None;self.no_parse(args,reason)
        self.no_parse(self.fixture(),'missing-authorization-request',authorization=False)

    def test_denied_and_unresolved_are_not_authorized(self):
        for outcome,reason,wire in [('denied','authorization-denied-or-invalidated','blocked'),('unresolved','authorization-inputs-unresolved','unresolved')]:
            args=self.fixture();args[9]=f.decision(args[8],outcome);args[10]=f.current(args[8],args[9]);self.no_parse(args,reason,wire)
        for outcome in ('allowed','admitted','satisfied','passed'):
            bad=self.fixture()[9];bad['outcome']=outcome
            with self.assertRaises(c.Rejection):c.encode(bad,'AuthorizationDecision')

    def test_current_negative_and_wrong_head_precede_parser(self):
        for status in ('invalidated','revoked','expired','superseded'):
            args=self.fixture();args[10]=f.current(args[8],args[9],status);self.no_parse(args,'authorization-current-invalidated','blocked')
        args=self.fixture();args[10]['current_head']['digest']='sha256:'+'0'*64;self.no_parse(args,'authorization-current-invalidated','blocked')
        args=self.fixture();args[10]['current_head']=None;self.no_parse(args,'authorization-current-invalidated','blocked')

    def test_current_unknown_unavailable_and_missing_cut_are_unresolved(self):
        for status in ('unknown','unavailable','reported_current'):
            args=self.fixture();args[10]=f.current(args[8],args[9],status)
            if status=='reported_current':args[10]['cut_token']=None
            self.no_parse(args,'authorization-currentness-unknown')

    def test_negative_current_is_not_hidden_by_missing_request_or_decision(self):
        for index in (8,9):
            args=self.fixture();args[10]=f.current(args[8],args[9],'revoked');args[index]=None
            self.no_parse(args,'authorization-current-invalidated','blocked')

    def test_denied_is_not_hidden_by_missing_request_or_unknown_handling(self):
        args=self.fixture();args[9]=f.decision(args[8],'denied');args[10]=f.current(args[8],args[9]);args[8]=None
        self.no_parse(args,'authorization-denied-or-invalidated','blocked')
        args=self.fixture();args[5]['predicates']['privacy']={'gap':'original privacy input not obtained'};args[6]=h.decision(args[5]);args[7]=h.current(args[5],args[6])
        args[8]=f.request_for_source(args[0],args[4],args[0]['required_sources'][0],c.handling_ref(c.encode(args[6],'HandlingDecision')))
        args[9]=f.decision(args[8],'denied');args[10]=f.current(args[8],args[9]);self.no_parse(args,'authorization-denied-or-invalidated','blocked')

    def test_authorized_never_repairs_missing_or_denied_handling_or_owner_read(self):
        self.no_parse(self.fixture(),'missing-handling-basis',handling=False)
        self.no_parse(self.fixture(),'missing-contract-source-read',owner=False)
        args=self.fixture();args[6]=h.decision(args[5],'denied');args[7]=h.current(args[5],args[6]);args[8]['handling']=c.handling_ref(c.encode(args[6],'HandlingDecision'));self.rebuild(args)
        self.no_parse(args,'handling-denied-or-invalidated','blocked')

    def test_each_unknown_or_gap_authority_dimension_fails_closed(self):
        for role in f.authority_inputs():
            for fault in ('gap','status','applicability','cut'):
                args=self.fixture();report=args[8]['authority_inputs'][role]
                if fault=='gap':report['reference']={'gap':'required original '+role+' not obtained'}
                elif fault=='status':report['status']='unknown'
                elif fault=='applicability':report['applicability']='unknown'
                else:report['cut_token']=None
                self.no_parse(self.rebuild(args),'authorization-inputs-unresolved')

    def test_each_reported_invalid_authority_dimension_blocks_before_unknown(self):
        for role in f.authority_inputs():
            args=self.fixture();args[8]['authority_inputs']['actor_authentication']['reference']={'gap':'actor not authenticated'}
            args[8]['authority_inputs'][role]['status']='invalidated';self.no_parse(self.rebuild(args),'authorization-denied-or-invalidated','blocked')

    def test_execution_scope_gap_is_not_an_implicit_not_applicable_profile(self):
        args=self.fixture();args[8]['execution_scope']={'gap':'no accepted applicability rule for this read'};self.no_parse(self.rebuild(args),'authorization-inputs-unresolved')
        for bad in (None,{}, {'not_applicable':'read'}, {'work_order':identity('WorkOrder','one')}):
            request=self.fixture()[8];request['execution_scope']=bad
            with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')

    def test_no_authority_dimension_is_omitted_or_defaulted_to_not_required(self):
        for role in f.authority_inputs():
            request=self.fixture()[8];del request['authority_inputs'][role]
            with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')
        for value in ('not_required','not_applicable','none'):
            request=self.fixture()[8];request['authority_inputs']['credential']['applicability']=value
            with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')

    def test_request_builder_requires_explicit_scope_and_authority_inputs(self):
        q,_,_,_,ctx,_,_,_,request,_,_=self.fixture()
        with self.assertRaises(TypeError):c.authorization_request(c.encode(q,'Query'),q['required_sources'][0],request['handling'],read_context_raw=ctx)
        self.assertEqual(c.decode(c.authorization_request(c.encode(q,'Query'),q['required_sources'][0],request['handling'],read_context_raw=ctx,execution_scope=request['execution_scope'],authority_inputs=request['authority_inputs']),'AuthorizationRequest'),request)

    def test_foreign_final_owner_reader_and_self_authentication_fields_reject(self):
        for kind,index,field in [('AuthorizationDecision',9,'authority'),('AuthorizationReadCandidate',10,'issuer')]:
            for owner in ('Data Handling Authority','Contract revision authority','BP05 Assessment Environment Authority'):
                value=self.fixture()[index];value[field]=owner
                with self.assertRaises(c.Rejection):c.encode(value,kind)
        for index,kind in ((8,'AuthorizationRequest'),(9,'AuthorizationDecision'),(10,'AuthorizationReadCandidate')):
            for field in ('authenticated','authorized','signature','gate_passed','grant_verified'):
                value=self.fixture()[index];value[field]='self-claim'
                with self.assertRaises(c.Rejection):c.encode(value,kind)

    def test_typed_reference_and_payload_hash_have_no_generic_fallback(self):
        request,decision,read=self.fixture()[8:];raw=c.encode(decision,'AuthorizationDecision');reference=c.authorization_ref(raw)
        self.assertEqual(reference['digest'],c.digest(raw));self.assertEqual(decision['payload_digest'],c.digest(c.encode(request,'AuthorizationRequest')))
        self.assertNotIn('digest',decision)
        bad=copy.deepcopy(decision);bad['payload_digest']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'authorization-payload-binding'):c.encode(bad,'AuthorizationDecision')
        for data in (b' '+raw,raw+b'\n',b'\xef\xbb\xbf'+raw,b'{}'):
            with self.assertRaises(c.Rejection):c.authorization_ref(data)

    def test_predecessor_requires_original_logical_key_and_distinct_revision(self):
        for fault in ('foreign','same_revision','absence','owner'):
            decision=self.fixture()[9]
            if fault=='foreign':decision['predecessor']['identity']['local_identity']='other'
            elif fault=='same_revision':decision['predecessor']['identity']['revision']=decision['identity']['revision']
            elif fault=='absence':decision['predecessor']={'kind':'expected_absent'}
            else:decision['predecessor']['authority']='Data Handling Authority'
            with self.assertRaises(c.Rejection):c.encode(decision,'AuthorizationDecision')
        args=self.fixture();args[9]['predecessor']={'gap':'existing predecessor not obtained'};args[10]=f.current(args[8],args[9]);self.no_parse(args,'authorization-inputs-unresolved')

    def test_old_handling_ref_cannot_bind_changed_handling_content(self):
        args=self.fixture();args[6]['reason']='changed original candidate bytes';args[7]=h.current(args[5],args[6])
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            with self.assertRaisesRegex(c.Rejection,'authorization-handling-binding'):self.assess(args)

    def test_old_current_response_cannot_bind_new_authorization_request_or_content(self):
        args=self.fixture();args[10]['request_digest']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'authorization-read-request-binding'):self.assess(args)
        args=self.fixture();args[10]['decision']['identity']['revision']='other'
        with self.assertRaisesRegex(c.Rejection,'authorization-read-decision-binding'):self.assess(args)
        args=self.fixture();args[10]['handling']['digest']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'authorization-handling-binding'):self.assess(args)

    def test_request_is_independent_of_decision_selected_upstream_inputs(self):
        for field in ('policy','actor_authentication','capability_route','time_boundary','use_boundary'):
            args=self.fixture();args[8]['authority_inputs'][field]['reference']['identity']['revision']='changed'
            with self.assertRaisesRegex(c.Rejection,'authorization-request-binding'):self.assess(args)
        for field in ('work_order','agent_run'):
            args=self.fixture();args[8]['execution_scope'][field]['local_identity']='changed'
            with self.assertRaisesRegex(c.Rejection,'authorization-request-binding'):self.assess(args)

    def test_full_consumption_request_is_not_projected_to_just_handling_ref(self):
        for fault in ('actor','destination','representation','purpose','request_id','phase','environment'):
            args=self.fixture();q=copy.deepcopy(args[0]);ctx=c.decode(args[4],'ContractReadContext')
            if fault=='actor':ctx['actor']['scope']['principal']['local_identity']='other-reader'
            elif fault=='destination':ctx['destination']['principal']['local_identity']='other-recipient'
            elif fault=='representation':ctx['representation']='source_reference'
            elif fault=='purpose':q['purpose']='other-purpose'
            elif fault=='request_id':q['request_id']='other-consumption'
            elif fault=='environment':q['environment']['identity']['revision']='other'
            else:q['phase']='restricted_test_execution';q['admission']=dict(reference=ref('MinimumTestAdmissionDecision','BP02 Test Admission Authority','admission'),environment=copy.deepcopy(q['environment']))
            request=args[8];args[8]=c.decode(c.authorization_request(c.encode(q,'Query'),q['required_sources'][0],request['handling'],read_context_raw=c.encode(ctx,'ContractReadContext'),execution_scope=request['execution_scope'],authority_inputs=request['authority_inputs']),'AuthorizationRequest')
            self.rebuild(args)
            with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
                with self.assertRaisesRegex(c.Rejection,'authorization-consumption-binding'):self.assess(args)

    def test_known_upstream_roles_cannot_be_filled_by_handling_or_final_decisions(self):
        for role in f.authority_inputs():
            request=self.fixture()[8];request['authority_inputs'][role]['reference']=ref('OperationAuthorizationDecision','BP03 Authorization Authority','self-authority')
            with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')
        for role,wrong in [('execution_grant',ref('AgentRunCapabilityGrant','BP03 Authorization Authority')),('credential',ref('ApprovalDecision','BP03 Approval and Control Authority')),('policy',ref('PrivacyPolicyRevision','Privacy Access Authority'))]:
            request=self.fixture()[8];request['authority_inputs'][role]['reference']=wrong
            with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')

    def test_unknown_source_roles_stay_candidates_and_cannot_self_assert_proof(self):
        request=self.fixture()[8];report=request['authority_inputs']['actor_authentication']
        self.assertTrue(report['reference']['type'].startswith('fixture.'));self.assertIn('unselected',report['reference']['authority'])
        self.assertEqual(c.decode(c.encode(request,'AuthorizationRequest'),'AuthorizationRequest'),request)
        report['verified']='self-claim'
        with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')

    def test_same_upstream_identity_version_cannot_have_conflicting_ref_bytes(self):
        request=self.fixture()[8];original=copy.deepcopy(request['authority_inputs']['policy']['reference'])
        request['authority_inputs']['applicability']['reference']=original
        c.encode(request,'AuthorizationRequest')
        original['digest']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'authorization-input-reference-conflict'):c.encode(request,'AuthorizationRequest')

    def test_duplicate_extra_or_oversized_authorization_packets_reject(self):
        args=self.fixture();q,r,d,raw,ctx,b,hd,hr,request,decision,read=args
        packets=dict(authorization_requests=(c.encode(request,'AuthorizationRequest'),),authorization_decisions=(c.encode(decision,'AuthorizationDecision'),),authorization_reads=(c.encode(read,'AuthorizationReadCandidate'),))
        hv=dict(handling_bases=(c.encode(b,'HandlingBasis'),),handling_decisions=(c.encode(hd,'HandlingDecision'),),handling_reads=(c.encode(hr,'HandlingReadCandidate'),))
        for key,value in packets.items():
            for bad,reason in ((value*2,'authorization-source-duplicate'),(value*65,'authorization-sequence'),(list(value),'authorization-sequence')):
                values=dict(packets);values[key]=bad
                with self.assertRaisesRegex(c.Rejection,reason):c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),read_context_raw=ctx,source_reads=h.source_reads(q,d,ctx),**hv,**values)
        bad=copy.deepcopy(read);bad['source']['identity']['local_identity']='not-requested';args[10]=bad
        with self.assertRaisesRegex(c.Rejection,'authorization-source-binding'):self.assess(args)

    def test_current_packet_alone_cannot_bypass_declared_native_cut(self):
        q,r,d,_,ctx,_,_,_,_,_,read=self.fixture();d['source_cuts'][0]['cuts']=[dict(encoding=None,locator=None)];q,r=bind(d);ctx=read_context(q)
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            with self.assertRaisesRegex(c.Rejection,'authorization-declared-cut-binding'):
                c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),read_context_raw=ctx,authorization_reads=(c.encode(read,'AuthorizationReadCandidate'),))

    def test_missing_context_does_not_infer_authenticated_actor_from_authorization(self):
        args=self.fixture();args[4]=None
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            out=c.assess(c.encode(args[0],'Query'),c.encode(args[1],'ReadCandidate'),declaration_raw=c.encode(args[2],'Declaration'),authorization_decisions=(c.encode(args[9],'AuthorizationDecision'),))
        self.assertEqual(out.reason,'missing-contract-read-context');self.assertEqual(out.wire_outcome,'unresolved')

    def test_reference_only_also_requires_independent_final_authorization(self):
        args=self.fixture();ctx=c.decode(args[4],'ContractReadContext');ctx['representation']='source_reference';args[4]=c.encode(ctx,'ContractReadContext')
        args[5]=h.basis(args[0],args[4],args[0]['required_sources'][0]);args[6]=h.decision(args[5]);args[7]=h.current(args[5],args[6])
        args[8]=f.request_for_source(args[0],args[4],args[0]['required_sources'][0],c.handling_ref(c.encode(args[6],'HandlingDecision')));self.rebuild(args)
        self.no_parse(args,'missing-authorization-request',authorization=False);self.no_parse(args,'contract-read-reference-only')

    def test_known_authorization_ref_headers_hold_in_all_generic_carriers(self):
        profiles=[('OperationAuthorizationDecision','BP03 Authorization Authority'),('ExecutionGrantSnapshot','BP03 Authorization Authority'),('ExecutionGrantStatusSnapshot','BP03 Authorization Authority'),('ApprovalDecision','BP03 Approval and Control Authority'),('CredentialGrant','BP03 Credential Authority')]
        for kind,owner in profiles:
            q,r,d=fixtures(sources=[ref(kind,owner)])
            for message,definition,path in [(q,'Query',lambda v:v['required_sources'][0]),(r,'ReadCandidate',lambda v:v['source_reports'][0]['source']),(d,'Declaration',lambda v:v['source_cuts'][0]['source'])]:
                c.encode(message,definition)
                for fault in ('owner','revision'):
                    bad=copy.deepcopy(message);reference=path(bad)
                    if fault=='owner':reference['authority']='Data Handling Authority'
                    else:del reference['identity']['revision']
                    with self.assertRaises(c.Rejection):c.encode(bad,definition)

    def test_same_authorization_identity_version_cannot_bind_two_source_bodies(self):
        q,r,d,raw,ctx,*_=self.fixture();other=copy.deepcopy(q['required_sources'][0]);other['identity']['local_identity']='second-contract'
        d['claims']['topology']['sources'].append(other);d['claims']['topology']['sources'].sort(key=c.common.canonical_json)
        d['source_cuts'].append(dict(source=other,cuts=[dict(encoding=c.CONTRACT_CONTENT,locator=other['digest'])]));d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
        q,r=bind(d);ctx=read_context(q);hv=h.inputs(q,d,ctx);av=f.for_handling(q,ctx,hv['handling_decisions'])
        decisions=[c.decode(x,'AuthorizationDecision') for x in av['authorization_decisions']];decisions[1]['identity']=copy.deepcopy(decisions[0]['identity']);decisions[1]['predecessor']=copy.deepcopy(decisions[0]['predecessor'])
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            with self.assertRaisesRegex(c.Rejection,'authorization-decision-identity-conflict'):
                c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),source_contents=(raw,),read_context_raw=ctx,source_reads=h.source_reads(q,d,ctx),**hv,
                         authorization_requests=av['authorization_requests'],authorization_decisions=tuple(c.encode(x,'AuthorizationDecision') for x in decisions))

    def test_original_source_cut_and_exact_source_digest_cannot_be_rebound(self):
        request=self.fixture()[8];request['consumption']['read_query']['original_cut']['locator']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'contract-read-original-cut'):c.encode(request,'AuthorizationRequest')
        args=self.fixture();args[10]['source']['digest']='sha256:'+'0'*64
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            with self.assertRaisesRegex(c.Rejection,'authorization-source-binding'):self.assess(args)

    def test_execution_admission_revision_drift_rejects_without_phase_change(self):
        args=self.fixture();q=args[0];q['phase']='restricted_test_execution';q['admission']=dict(reference=ref('MinimumTestAdmissionDecision','BP02 Test Admission Authority','admission'),environment=copy.deepcopy(q['environment']));args[1]=reply(q)
        args[5]=h.basis(q,args[4],q['required_sources'][0]);args[6]=h.decision(args[5]);args[7]=h.current(args[5],args[6]);href=c.handling_ref(c.encode(args[6],'HandlingDecision'))
        changed=copy.deepcopy(q);changed['admission']['reference']['identity']['revision']='2';args[8]=f.request_for_source(changed,args[4],q['required_sources'][0],href);self.rebuild(args)
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            with self.assertRaisesRegex(c.Rejection,'authorization-consumption-binding'):self.assess(args)

    def test_credential_downstream_grant_cannot_authorize_its_own_upstream(self):
        for kind in ('CredentialGrant','CredentialGrantDecision','CredentialUseReservation'):
            request=self.fixture()[8];request['authority_inputs']['credential']['reference']=ref(kind,'BP03 Credential Authority','downstream')
            with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')
        request=self.fixture()[8];credential=request['authority_inputs']['credential']['reference']
        self.assertEqual(credential['type'],'CredentialRevision');self.assertIn('unselected',credential['authority'])
        del credential['identity']['revision']
        with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')

    def test_approval_preserves_unresolved_original_identity_shape_without_choosing_owner(self):
        for versioned in (False,True):
            args=self.fixture();reference=args[8]['authority_inputs']['approval']['reference']
            if versioned:reference['identity']['revision']='supplied-original-version'
            self.assertEqual(reference['type'],'ApprovalUseReservation');self.assertIn('unselected',reference['authority'])
            request=c.decode(c.encode(args[8],'AuthorizationRequest'),'AuthorizationRequest');self.assertEqual(request['authority_inputs']['approval']['reference'],reference)
            out=self.assess(self.rebuild(args));self.assertEqual(out.wire_outcome,'unresolved');self.assertEqual(out.remaining_proofs,c.UNPROVEN);self.assertFalse(hasattr(out,'approval_consumed'))
        request=self.fixture()[8];request['authority_inputs']['approval']['reference']=ref('ApprovalDecision','BP03 Approval and Control Authority','decision-alone')
        with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')

    def test_unselected_source_identity_forms_are_preserved_without_inventing_revisions(self):
        for role in ('actor_authentication','applicability','capability_route','lifecycle','time_boundary','use_boundary'):
            request=self.fixture()[8];reference=request['authority_inputs'][role]['reference'];del reference['identity']['revision']
            decoded=c.decode(c.encode(request,'AuthorizationRequest'),'AuthorizationRequest')
            self.assertEqual(decoded['authority_inputs'][role]['reference'],reference)
        request=self.fixture()[8];del request['authority_inputs']['policy']['reference']['identity']['revision']
        with self.assertRaises(c.Rejection):c.encode(request,'AuthorizationRequest')

    def test_intermediate_grants_keep_unresolved_producer_and_supplied_identity_form(self):
        for role in ('work_order_grant','agent_run_grant'):
            for versioned in (False,True):
                args=self.fixture();reference=args[8]['authority_inputs'][role]['reference']
                self.assertIn('unselected',reference['authority']);self.assertNotIn('revision',reference['identity'])
                if versioned:reference['identity']['revision']='supplied-original-version'
                request=c.decode(c.encode(args[8],'AuthorizationRequest'),'AuthorizationRequest');self.assertEqual(request['authority_inputs'][role]['reference'],reference)
                out=self.assess(self.rebuild(args));self.assertEqual(out.wire_outcome,'unresolved');self.assertEqual(out.remaining_proofs,c.UNPROVEN)
                q,r,d=fixtures(sources=[copy.deepcopy(reference)])
                for value,kind in ((q,'Query'),(r,'ReadCandidate'),(d,'Declaration')):c.encode(value,kind)

    def test_known_commercial_and_admission_sources_cannot_impersonate_unselected_roles(self):
        for role in ('actor_authentication','applicability','capability_route','lifecycle','policy','time_boundary','use_boundary'):
            for wrong_type in ('ExecutionIntent','ExecutionGrant','ExecutionIntentSnapshot','WorkOrderAdmissionRequest','WorkOrderAdmissionDecision','ApprovalRequest','SystemSafetyInterventionDecision','Credential','CredentialRef','SecretRef'):
                q,r,d,raw,ctx,b,hd,hr,request,decision,read=self.fixture()
                request['authority_inputs'][role]['reference']=ref(wrong_type,'BP03 Authorization Authority','wrong-source-role')
                # Only this reference is semantically wrong; the three forged wire
                # packets otherwise agree, including all request and body hashes.
                request_raw=c.common.canonical_json(request);decision['request']=copy.deepcopy(request);decision['payload_digest']=c.digest(request_raw)
                decision_raw=c.common.canonical_json(decision);reference=dict(type=decision['type'],authority=decision['authority'],identity=decision['identity'],digest=c.digest(decision_raw))
                read['decision']=reference;read['current_head']=copy.deepcopy(reference)
                query=dict(encoding='veronica-operation-authorization-read-query-jcs-v1',authorization_request_digest=c.digest(request_raw),decision=reference,handling=request['handling'],source=request['consumption']['read_query']['source'])
                read['request_digest']=c.digest(c.encode(query,'AuthorizationReadQuery'))
                with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
                    with self.assertRaises(c.Rejection):
                        c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),source_contents=(raw,),read_context_raw=ctx,source_reads=h.source_reads(q,d,ctx),
                            handling_bases=(c.encode(b,'HandlingBasis'),),handling_decisions=(c.encode(hd,'HandlingDecision'),),handling_reads=(c.encode(hr,'HandlingReadCandidate'),),
                            authorization_requests=(request_raw,),authorization_decisions=(decision_raw,),authorization_reads=(c.encode(read,'AuthorizationReadCandidate'),))

if __name__=='__main__':unittest.main()
