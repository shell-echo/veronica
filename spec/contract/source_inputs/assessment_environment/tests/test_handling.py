"""Independent untrusted handling basis/decision/current inputs, never authorization."""
import copy
import unittest
from unittest.mock import patch
import contract as c
from test_contract import ref
from test_contract import fixtures
from test_declaration import bind
from test_source_cut import source,environment,read_context
import handling_fixtures as f

class HandlingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=environment(source())
        q,r,d,raw=copy.deepcopy(cls.base);ctx=read_context(q);b=f.basis(q,ctx,q['required_sources'][0]);h=f.decision(b);read=f.current(b,h)
        cls.complete=(q,r,d,raw,ctx,b,h,read)

    def fixture(self):
        return copy.deepcopy(self.complete)

    def assess(self,q,r,d,raw,ctx,b,h,read,*,owner=True):
        from authorization_fixtures import for_handling
        decisions=() if h is None else (c.encode(h,'HandlingDecision'),)
        return c.assess(c.encode(q,'Query'),None if r is None else c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),source_contents=(raw,),read_context_raw=ctx,
                        source_reads=f.source_reads(q,d,ctx) if owner else (),
                        handling_bases=() if b is None else (c.encode(b,'HandlingBasis'),),handling_decisions=decisions,handling_reads=() if read is None else (c.encode(read,'HandlingReadCandidate'),),**for_handling(q,ctx,decisions))

    def no_parse(self,args,reason,wire='unresolved',**kwargs):
        args=list(args);args[3]=b'{}'
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):out=self.assess(*args,**kwargs)
        self.assertEqual(out.reason,reason);self.assertEqual(out.wire_outcome,wire)

    def reject_basis_before_parse(self,basis,code=None):
        q,r,d,raw,ctx,_,h,read=self.fixture()
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            with self.assertRaisesRegex(c.Rejection,code or 'environment-source-interface'):
                c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),source_contents=(raw,),read_context_raw=ctx,
                         source_reads=f.source_reads(q,d,ctx),handling_bases=(c.common.canonical_json(basis),),
                         handling_decisions=(c.encode(h,'HandlingDecision'),),handling_reads=(c.encode(read,'HandlingReadCandidate'),))

    def test_complete_typed_handling_ref_matches_original_bytes_and_remains_unverified(self):
        args=self.fixture();h=args[6];raw=c.encode(h,'HandlingDecision');ref=c.handling_ref(raw)
        self.assertEqual(ref['digest'],c.digest(raw));self.assertEqual(ref['type'],'DataHandlingDecision');self.assertNotIn('digest',h)
        out=self.assess(*args);self.assertEqual(out.reason,'source-authentication-currentness-unproven')
        self.assertEqual(out.wire_outcome,'unresolved');self.assertEqual(out.remaining_proofs,c.UNPROVEN)
        for name in ('authorized','authenticated','gate_passed'):self.assertFalse(hasattr(out,name))

    def test_handling_request_binds_actor_action_source_destination_environment_and_purpose(self):
        q,_,_,_,ctx,b,_,_=self.fixture();request=b['request'];self.assertEqual(request['environment_query'],q)
        self.assertEqual(request['read_query']['context'],c.decode(ctx,'ContractReadContext'))
        for field in ('source','environment_query_digest'):
            bad=copy.deepcopy(request)
            if field=='source':bad['read_query']['source']['identity']['revision']='changed'
            else:bad['read_query'][field]='sha256:'+'0'*64
            with self.assertRaises(c.Rejection):c.encode(bad,'HandlingRequest')

    def test_wrong_kind_owner_version_and_self_auth_fields_reject(self):
        for fault in ('type','authority','revision','authenticated','authorized','signature','current_head'):
            *_,h,read=self.fixture();bad=copy.deepcopy(h)
            if fault=='revision':del bad['identity']['revision']
            else:bad[fault]='self-claim'
            with self.assertRaises(c.Rejection):c.encode(bad,'HandlingDecision')

    def test_predecessor_is_exact_original_key_not_invented_absence_or_same_version(self):
        for fault in ('absence','foreign','same_version','owner'):
            h=self.fixture()[6]
            if fault=='absence':h['predecessor']={'kind':'expected_absent'}
            elif fault=='foreign':h['predecessor']['identity']['local_identity']='other-key'
            elif fault=='same_version':h['predecessor']['identity']['revision']=h['identity']['revision']
            else:h['predecessor']['authority']='BP03 Authorization Authority'
            with self.assertRaises(c.Rejection):c.encode(h,'HandlingDecision')
        args=list(self.fixture());args[6]['predecessor']={'gap':'handling first-issuance not selected'};args[7]=f.current(args[5],args[6])
        self.no_parse(args,'handling-inputs-unresolved')

    def test_missing_basis_decision_current_or_owner_read_precedes_content(self):
        for index,reason in [(5,'missing-handling-basis'),(6,'missing-handling-decision'),(7,'missing-handling-current-read')]:
            args=list(self.fixture());args[index]=None;self.no_parse(args,reason)
        self.no_parse(self.fixture(),'missing-contract-source-read',owner=False)

    def test_denied_and_unresolved_decisions_precede_content_without_grant(self):
        for outcome,reason,wire in [('denied','handling-denied-or-invalidated','blocked'),('unresolved','handling-inputs-unresolved','unresolved')]:
            args=list(self.fixture());args[6]=f.decision(args[5],outcome);args[7]=f.current(args[5],args[6]);self.no_parse(args,reason,wire)

    def test_invalidated_unknown_unavailable_or_gap_current_read_precedes_content(self):
        for status in ('invalidated','unknown','unavailable','reported_current'):
            args=list(self.fixture());args[7]=f.current(args[5],args[6],status)
            if status=='reported_current':args[7]['cut_token']=None
            self.no_parse(args,'handling-current-invalidated' if status=='invalidated' else 'handling-currentness-unknown','blocked' if status=='invalidated' else 'unresolved')

    def test_changed_current_head_and_old_read_response_cannot_match(self):
        args=list(self.fixture());args[7]['current_head']['digest']='sha256:'+'0'*64
        self.no_parse(args,'handling-current-invalidated','blocked')
        args=list(self.fixture());args[7]['request_digest']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'handling-read-request-binding'):self.assess(*args)
        args=list(self.fixture());args[7]['decision']['identity']['revision']='foreign'
        with self.assertRaisesRegex(c.Rejection,'handling-read-decision-binding'):self.assess(*args)

    def test_foreign_current_reader_and_authorization_owner_cannot_sign_handling(self):
        for owner in ('BP05 Assessment Environment Authority','BP03 Authorization Authority','Contract revision authority'):
            read=self.fixture()[7];read['issuer']=owner
            with self.assertRaises(c.Rejection):c.encode(read,'HandlingReadCandidate')

    def test_old_decision_cannot_cross_actor_destination_representation_or_purpose(self):
        for fault in ('actor','destination','representation','purpose','environment'):
            args=list(self.fixture());q,r,d,raw,ctx,b,h,read=args
            if fault in ('purpose','environment'):
                if fault=='purpose':d['purpose']='other-purpose'
                else:d['identity']['revision']='2'
                q,r=bind(d);ctx=read_context(q)
            else:
                value=c.decode(ctx,'ContractReadContext')
                if fault=='actor':value['actor']['scope']['principal']['local_identity']='other-actor'
                elif fault=='destination':value['destination']['principal']['local_identity']='other-recipient'
                else:value['representation']='source_reference'
                ctx=c.encode(value,'ContractReadContext')
            with self.assertRaisesRegex(c.Rejection,'handling-consumption-binding'):
                self.assess(q,r,d,raw,ctx,b,h,read)

    def test_independent_basis_detects_policy_classification_order_output_and_current_drift(self):
        for fault in ('policy','output','current','class_version'):
            args=list(self.fixture());b=args[5]
            if fault=='policy':b['policy']['identity']['revision']='changed'
            elif fault=='current':b['classifications'][0]['cut_token']='changed-current-cut'
            elif fault=='class_version':b['classifications'][0]['decision']['identity']['revision']='changed'
            else:b['classifications'][0]['outputs'][0]['identity']['local_identity']='changed-output'
            if fault!='policy':
                f.sync_classifications(b)
            with self.assertRaisesRegex(c.Rejection,'handling-basis-binding'):self.assess(*args)

    def test_declared_policy_order_is_preserved_not_replaced_by_json_sort(self):
        args=list(self.fixture());b=args[5];first=b['classifications'][0];first['decision']['identity']['local_identity']='z-first'
        second=copy.deepcopy(first);second['decision']['identity']['local_identity']='a-second';b['classifications']=[first,second]
        f.sync_classifications(b)
        self.assertEqual(c.decode(c.encode(b,'HandlingBasis'),'HandlingBasis')['classifications'][0]['decision']['identity']['local_identity'],'z-first')
        h=f.decision(b);read=f.current(b,h)
        changed=copy.deepcopy(b);changed['classifications'].reverse()
        f.sync_classifications(changed)
        with self.assertRaisesRegex(c.Rejection,'handling-basis-binding'):self.assess(*args[:5],changed,h,read)

    def test_consumer_snapshots_require_expected_sequence_outputs_and_coverage(self):
        for group in ('privacy','lifecycle','export','content_safety'):
            for fault in ('missing','output','source','representation'):
                b=self.fixture()[5];classes=b['predicates'][group][0]['classification_snapshot']
                if fault=='missing':classes.pop()
                elif fault=='output':classes[0]['outputs'][0]['identity']['local_identity']='other-class'
                elif fault=='source':classes[0]['source']['digest']='sha256:'+'0'*64
                else:classes[0]['representation']='source_reference'
                with self.assertRaises(c.Rejection):c.encode(b,'HandlingBasis')

    def test_duplicate_classification_output_predicate_or_wrong_known_owner_rejects(self):
        for fault in ('classification','output','predicate','class_owner','predicate_owner','class_revision'):
            b=self.fixture()[5]
            if fault=='classification':b['classifications'].append(copy.deepcopy(b['classifications'][0]))
            elif fault=='output':b['classifications'][0]['outputs']*=2
            elif fault=='predicate':b['predicates']['privacy']*=2
            elif fault=='class_owner':b['classifications'][0]['decision']['authority']='Data Handling Authority'
            elif fault=='class_revision':del b['classifications'][0]['decision']['identity']['revision']
            else:b['predicates']['privacy'][0]['reference']['authority']='Data Handling Authority'
            f.sync_classifications(b)
            with self.assertRaises(c.Rejection):c.encode(b,'HandlingBasis')

    def test_unresolved_classification_has_empty_outputs_and_current_unknown_stops(self):
        b=self.fixture()[5];b['classifications'][0]['outcome']='unresolved'
        with self.assertRaisesRegex(c.Rejection,'handling-classification-output'):c.encode(b,'HandlingBasis')
        b['classifications'][0]['outputs']=[]
        f.sync_classifications(b)
        args=list(self.fixture());args[5]=b;args[6]=f.decision(b);args[7]=f.current(b,args[6]);self.no_parse(args,'handling-inputs-unresolved')

    def test_policy_and_registry_gaps_are_not_inapplicable_or_known_registry(self):
        for fault in ('policy','registry','classifier'):
            args=list(self.fixture());b=args[5]
            if fault=='policy':b['policy']={'gap':'original policy issuer/key not selected'}
            else:
                b['classifications'][0]['class_registry' if fault=='registry' else 'classifier_policy']={'gap':'not obtained'}
                f.sync_classifications(b)
            args[6]=f.decision(b);args[7]=f.current(b,args[6]);self.no_parse(args,'handling-inputs-unresolved')

    def test_unknown_or_denied_predicate_is_not_silently_not_applicable(self):
        for group in ('privacy','lifecycle','export','content_safety'):
            for fault in ('gap','unknown','denied','invalidated'):
                args=list(self.fixture());b=args[5]
                if fault=='gap':b['predicates'][group]={'gap':'applicability/current input unknown'}
                elif fault=='unknown':b['predicates'][group][0]['evaluation']='unknown'
                elif fault=='denied':b['predicates'][group][0]['evaluation']='reported_denied'
                else:b['predicates'][group][0]['status']='invalidated'
                args[6]=f.decision(b);args[7]=f.current(b,args[6]);negative=fault in ('denied','invalidated')
                self.no_parse(args,'handling-denied-or-invalidated' if negative else 'handling-inputs-unresolved','blocked' if negative else 'unresolved')

    def test_reference_only_is_not_a_handling_exemption(self):
        q,r,d,raw,ctx,_,_,_=self.fixture();value=c.decode(ctx,'ContractReadContext');value['representation']='source_reference';ctx=c.encode(value,'ContractReadContext')
        self.no_parse((q,r,d,raw,ctx,None,None,None),'missing-handling-basis')

    def test_payload_digest_and_canonical_bytes_cannot_be_replaced_by_generic_hash(self):
        h=self.fixture()[6];h['payload_digest']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'handling-payload-binding'):c.encode(h,'HandlingDecision')
        h=self.fixture()[6];raw=c.encode(h,'HandlingDecision')
        for bad in (b' '+raw,raw+b'\n',b'\xef\xbb\xbf'+raw,b'{"arbitrary":"object"}'):
            with self.assertRaises(c.Rejection):c.handling_ref(bad)

    def test_duplicate_extra_and_oversized_input_tuples_reject(self):
        q,r,d,raw,ctx,b,h,read=self.fixture();values=dict(handling_bases=(c.encode(b,'HandlingBasis'),),handling_decisions=(c.encode(h,'HandlingDecision'),),handling_reads=(c.encode(read,'HandlingReadCandidate'),))
        for key in values:
            bad=dict(values);bad[key]=values[key]*2
            with self.assertRaisesRegex(c.Rejection,'handling-source-duplicate'):
                c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),source_contents=(raw,),read_context_raw=ctx,source_reads=f.source_reads(q,d,ctx),**bad)
            bad=dict(values);bad[key]=values[key]*65
            with self.assertRaisesRegex(c.Rejection,'handling-sequence'):
                c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),read_context_raw=ctx,**bad)
        bad=copy.deepcopy(read);bad['source']['identity']['local_identity']='foreign'
        with self.assertRaisesRegex(c.Rejection,'handling-source-binding'):self.assess(q,r,d,raw,ctx,b,h,bad)

    def test_original_owner_negative_and_handling_denial_do_not_override_each_others_ownership(self):
        args=list(self.fixture());args[6]=f.decision(args[5],'denied');args[7]=f.current(args[5],args[6]);args[1]['disposition']='unknown'
        self.no_parse(args,'handling-denied-or-invalidated','blocked')

    def test_complete_candidate_still_checks_native_content_and_final_authorization_is_unproved(self):
        args=list(self.fixture());args[3]=b'{}'
        with self.assertRaises(c.Rejection):self.assess(*args)
        out=self.assess(*self.fixture());self.assertEqual(out.remaining_proofs,c.UNPROVEN)
        self.assertIn('permissions',' '.join(out.remaining_proofs));self.assertEqual(out.wire_outcome,'unresolved')

    def test_known_owner_and_version_constraints_survive_generic_source_carriers(self):
        def corrupt(value,kind,fault):
            if type(value) is dict:
                if set(value)=={'type','authority','identity','digest'} and value['type']==kind:
                    if fault=='owner':value['authority']='wrong-original-owner'
                    else:del value['identity']['revision']
                else:
                    for child in value.values():corrupt(child,kind,fault)
            elif type(value) is list:
                for child in value:corrupt(child,kind,fault)
        for kind,owner in [('DataHandlingDecision','Data Handling Authority'),('DataClassificationDecision','Data Classification Authority'),('ContentSafetyDecision','Content Safety Authority'),('ExportEligibilityDecision','Export Governance Authority')]:
            for fault in ('owner','revision'):
                for carrier in ('Query','ReadCandidate','Declaration'):
                    q,r,d=fixtures(sources=[ref(kind,owner,'known-source')]);value={'Query':q,'ReadCandidate':r,'Declaration':d}[carrier]
                    corrupt(value,kind,fault)
                    with self.assertRaises(c.Rejection):c.encode(value,carrier)

    def test_one_handling_identity_version_cannot_be_rebound_across_sources(self):
        q,r,d,raw,ctx,b,h,read=self.fixture();other=copy.deepcopy(q['required_sources'][0]);other['identity']['local_identity']='second-contract'
        d['claims']['topology']['sources'].append(other);d['claims']['topology']['sources'].sort(key=c.common.canonical_json)
        d['source_cuts'].append(dict(source=other,cuts=[dict(encoding=c.CONTRACT_CONTENT,locator=other['digest'])]));d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
        q,r=bind(d);ctx=read_context(q);b1=f.basis(q,ctx,q['required_sources'][0]);b2=f.basis(q,ctx,q['required_sources'][1]);h1=f.decision(b1);h2=f.decision(b2)
        h2['identity']=copy.deepcopy(h1['identity']);h2['predecessor']=copy.deepcopy(h1['predecessor'])
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            with self.assertRaisesRegex(c.Rejection,'handling-decision-identity-conflict'):
                c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),source_contents=(raw,),read_context_raw=ctx,
                         source_reads=f.source_reads(q,d,ctx),handling_bases=tuple(c.encode(x,'HandlingBasis') for x in (b1,b2)),handling_decisions=tuple(c.encode(x,'HandlingDecision') for x in (h1,h2)))

    def test_current_read_without_basis_cannot_bypass_declared_native_cut_binding(self):
        q,r,d,raw,ctx,b,h,read=self.fixture();d['source_cuts'][0]['cuts'][0]['encoding']='unselected-other-cut';q,r=bind(d);ctx=read_context(q)
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature native parse')):
            with self.assertRaisesRegex(c.Rejection,'handling-declared-cut-binding'):
                self.assess(q,r,d,raw,ctx,None,None,read)

    def test_known_downstream_decisions_cannot_fill_policy_or_registry_roles(self):
        for position in ('policy','classifier_policy','class_registry'):
            for kind,owner in [('DataHandlingDecision','Data Handling Authority'),('DataClassificationDecision','Data Classification Authority'),('ContentSafetyDecision','Content Safety Authority'),('OperationAuthorizationDecision','BP03 Authorization Authority')]:
                b=self.fixture()[5];wrong=ref(kind,owner,'downstream-decision')
                if position=='policy':b['policy']=wrong
                else:b['classifications'][0][position]=wrong;f.sync_classifications(b)
                with self.assertRaises(c.Rejection):c.encode(b,'HandlingBasis')

    def test_content_safety_original_ref_need_not_contain_complete_classification_fields(self):
        args=self.fixture();predicate=args[5]['predicates']['content_safety'][0]
        original=copy.deepcopy(predicate['reference'])
        self.assertEqual(set(original),{'type','authority','identity','digest'})
        self.assertEqual(predicate['source_binding']['kind'],'applicable_refs')
        self.assertNotIn('sequence',predicate['source_binding'])
        self.assertEqual(predicate['classification_snapshot'],args[5]['classifications'])
        self.assertEqual(self.assess(*args).wire_outcome,'unresolved')
        self.assertEqual(predicate['reference'],original)

    def test_nonclassification_dependent_predicate_is_preserved_but_not_proved_inapplicable(self):
        for group in ('privacy','content_safety'):
            args=list(self.fixture());p=args[5]['predicates'][group][0]
            p['classification_dependency']='reported_independent';p['source_binding']=dict(kind='applicable_refs',references=[])
            args[6]=f.decision(args[5]);args[7]=f.current(args[5],args[6])
            self.no_parse(args,'handling-inputs-unresolved')

    def test_classification_dependent_three_groups_require_full_original_sequence(self):
        for group in ('privacy','lifecycle','export'):
            b=self.fixture()[5];b['predicates'][group][0]['source_binding']=dict(kind='applicable_refs',references=[])
            with self.assertRaisesRegex(c.Rejection,'handling-predicate-source-sequence'):c.encode(b,'HandlingBasis')
        b=self.fixture()[5];b['predicates']['privacy'][0]['source_binding']['sequence'][0]['outputs'][0]['identity']['local_identity']='different-source-output'
        with self.assertRaisesRegex(c.Rejection,'handling-predicate-source-sequence'):c.encode(b,'HandlingBasis')

    def test_available_predicate_ref_survives_unknown_consumer_classification_snapshot(self):
        args=list(self.fixture());b=args[5];b['classifications']={'gap':'consumer classification inputs not obtained'}
        for entries in b['predicates'].values():
            for p in entries:
                p['classification_snapshot']=copy.deepcopy(b['classifications']);p['classification_dependency']='unknown'
                p['source_binding']=dict(kind='applicable_refs',references=[])
        args[6]=f.decision(b);args[7]=f.current(b,args[6])
        self.no_parse(args,'handling-inputs-unresolved')

    def test_known_source_and_other_policy_facts_cannot_fill_three_unselected_policy_roles(self):
        for position in ('policy','classifier_policy','class_registry'):
            for kind,owner in [('PrivacyPolicyRevision','Privacy Access Authority'),('RetentionPolicyRevision','Data Lifecycle Authority'),('ContractRevision','Contract revision authority'),('ConsentStatusSnapshot','Consent Projection Authority'),('DataClassRef','unselected-registry-owner')]:
                b=self.fixture()[5];wrong=ref(kind,owner,'wrong-role')
                q=self.fixture()[0];q['required_sources']=[wrong];c.encode(q,'Query')
                if position=='policy':b['policy']=wrong
                else:b['classifications'][0][position]=wrong;f.sync_classifications(b)
                self.reject_basis_before_parse(b)

    def test_content_safety_upstream_cannot_consume_handling_final_authorization_or_unrelated_fact(self):
        for kind,owner in [('DataHandlingDecision','Data Handling Authority'),('OperationAuthorizationDecision','BP03 Authorization Authority'),('MinimumTestAdmissionDecision','BP05 Assessment Admission Authority'),('ContractRevision','Contract revision authority')]:
            b=self.fixture()[5];wrong=ref(kind,owner,'downstream-or-source')
            q=self.fixture()[0];q['required_sources']=[wrong];c.encode(q,'Query')
            b['predicates']['content_safety'][0]['source_binding']['references']=[wrong]
            self.reject_basis_before_parse(b,'handling-predicate-upstream-role')

    def test_each_safety_kind_preserves_its_original_explicit_upstream_predicate_roles(self):
        r2=[('DataClassificationDecision','Data Classification Authority'),('PrivacyBasisDecision','Privacy Access Authority'),('ConversationPrivacyAccessDecision','Privacy Access Authority'),('MemoryPrivacyUseDecision','Privacy Access Authority'),('DataRetentionDecision','Data Lifecycle Authority'),('DataHoldDecision','Data Lifecycle Authority'),('SemanticDeletionDecision','Data Lifecycle Authority'),('DeletionCompletionDecision','Data Lifecycle Authority'),('ExportEligibilityDecision','Export Governance Authority')]
        content=('ContentSafetyDecision','Content Safety Authority');interpretation=('ContentInterpretationSafetyDecision','Content Interpretation Safety Authority');skill=('SkillSafetyDecision','Skill Safety Authority');scan=('ArtifactScanDecision','Artifact Scan Authority')
        for (kind,owner),additional in [(content,[]),(interpretation,[content,skill,scan]),(skill,[content,interpretation,scan]),(scan,[content,interpretation])]:
            args=list(self.fixture());p=args[5]['predicates']['content_safety'][0];p['reference']=ref(kind,owner,'original-safety')
            p['source_binding']['references']=[ref(t,o,'upstream-'+t) for t,o in r2+additional]
            args[6]=f.decision(args[5]);args[7]=f.current(args[5],args[6]);out=self.assess(*args)
            self.assertEqual(out.reason,'source-authentication-currentness-unproven');self.assertEqual(out.wire_outcome,'unresolved');self.assertEqual(out.remaining_proofs,c.UNPROVEN)

    def test_safety_kinds_reject_self_dependency_and_other_kinds_downstream_roles(self):
        content=('ContentSafetyDecision','Content Safety Authority');interpretation=('ContentInterpretationSafetyDecision','Content Interpretation Safety Authority');skill=('SkillSafetyDecision','Skill Safety Authority');scan=('ArtifactScanDecision','Artifact Scan Authority')
        for kind,owner in (content,interpretation,skill,scan):
            b=self.fixture()[5];p=b['predicates']['content_safety'][0];p['reference']=ref(kind,owner,'original-safety')
            p['source_binding']['references']=[copy.deepcopy(p['reference'])]
            self.reject_basis_before_parse(b,'handling-predicate-upstream-self')
        for (kind,owner),(other,other_owner) in [(content,interpretation),(content,skill),(content,scan),(scan,skill)]:
            b=self.fixture()[5];p=b['predicates']['content_safety'][0];p['reference']=ref(kind,owner,'original-safety')
            p['source_binding']['references']=[ref(other,other_owner,'other-safety')]
            self.reject_basis_before_parse(b,'handling-predicate-upstream-role')

    def test_r2_predicates_cannot_bind_downstream_handling_authorization_or_safety(self):
        for group in ('privacy','lifecycle','export'):
            for kind,owner in [('DataHandlingDecision','Data Handling Authority'),('OperationAuthorizationDecision','BP03 Authorization Authority'),('ContentSafetyDecision','Content Safety Authority')]:
                b=self.fixture()[5];p=b['predicates'][group][0];p['classification_dependency']='unknown'
                p['source_binding']=dict(kind='applicable_refs',references=[ref(kind,owner,'downstream')])
                self.reject_basis_before_parse(b,'handling-predicate-upstream-role')

    def test_artifact_scan_missing_each_required_upstream_stops_before_native_parse(self):
        content=ref('ContentSafetyDecision','Content Safety Authority','scan-content-safety')
        interpretation=ref('ContentInterpretationSafetyDecision','Content Interpretation Safety Authority','scan-interpretation')
        for refs in ([],[content],[interpretation]):
            b=self.fixture()[5];p=b['predicates']['content_safety'][0];p['reference']=ref('ArtifactScanDecision','Artifact Scan Authority','original-scan')
            p['source_binding']=dict(kind='applicable_refs',references=copy.deepcopy(refs))
            self.reject_basis_before_parse(b,'handling-scan-required-upstream')
        b=self.fixture()[5];p=b['predicates']['content_safety'][0];p['reference']=ref('ArtifactScanDecision','Artifact Scan Authority','original-scan')
        p['source_binding']=dict(kind='full_sequence',sequence=copy.deepcopy(b['classifications']))
        self.reject_basis_before_parse(b,'handling-scan-required-upstream')

    def test_artifact_scan_two_required_refs_remain_unverified_and_gap_does_not_parse(self):
        args=list(self.fixture());p=args[5]['predicates']['content_safety'][0];p['reference']=ref('ArtifactScanDecision','Artifact Scan Authority','original-scan')
        p['source_binding']=dict(kind='applicable_refs',references=[ref('ContentSafetyDecision','Content Safety Authority','scan-content-safety'),ref('ContentInterpretationSafetyDecision','Content Interpretation Safety Authority','scan-interpretation')])
        args[6]=f.decision(args[5]);args[7]=f.current(args[5],args[6])
        with patch.object(c,'_source_contents',wraps=c._source_contents) as parser:out=self.assess(*args)
        parser.assert_called_once();self.assertEqual(out.reason,'source-authentication-currentness-unproven');self.assertEqual(out.wire_outcome,'unresolved');self.assertEqual(out.remaining_proofs,c.UNPROVEN)
        p['source_binding']={'gap':'required scan upstream references not obtained'}
        args[6]=f.decision(args[5]);args[7]=f.current(args[5],args[6]);self.no_parse(args,'handling-inputs-unresolved')

if __name__=='__main__':unittest.main()
