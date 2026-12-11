"""Synthetic full-declaration edges only; never ordinary read execution."""
from dataclasses import FrozenInstanceError, replace
import hashlib
import json
import unittest
from unittest.mock import patch

import read_binding as r
import test_native as f
from test_source import anchor


def jcs_ascii(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()


def sha(raw):
    return 'sha256:'+hashlib.sha256(raw).hexdigest()


def wire(value):
    # A separate fixture transcription, not the production dataclass walker.
    if value is None or type(value) is str:return value
    if type(value) is tuple:return [wire(item) for item in value]
    return {name:wire(item) for name,item in vars(value).items()}


class ReadBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f.NativeTests.setUpClass();cls.fixture=f.NativeTests();cls.native=cls.fixture.arguments()
        cls.target=cls.native['expected_ref'];cls.cut=anchor('source-cut',f.f.SCENARIO)
        cls.scope=r.q.Request(anchor('reader'),tuple(anchor(name) for name in ('reader-business','reader-client','reader-tenant','reader-principal')),
            'read-query','consumer','occurrence','read','design-inspection','scenario-native-closure-jcs-v1','destination',anchor('environment'))
        closure=dict(root=sha(cls.native['raw']),branches=[sha(raw) for raw in cls.native['branch_contents']],
                     rows=[sha(raw) for raw in cls.native['row_contents']])
        cls.read=r.Read(cls.target,cls.scope,cls.cut,sha(jcs_ascii(closure)))
        cls.payload= jcs_ascii(dict(profile='scenario-native-read-binding-v1',kind='read',content=wire(cls.read)))
        cls.classes=tuple(cls.classification(index) for index in (1,2))
        cls.handling=cls.handling_for(cls.classes)
        context=r.AuthorizationContext(anchor('workorder'),anchor('agent-run'),(anchor('wo-grant'),anchor('run-grant')),
            anchor('authorization-policy'),cls.dhd_ref(cls.handling),anchor('actual-read-boundary'),(anchor('authorization-source'),),
            anchor('governed-bounds'),anchor('capability-port'),anchor('capability-profile'),(anchor('current-lifecycle'),),(),(),'authorization-request','expected_absence',None)
        cls.authorization=r.Authorization(r.Issued('BP03 Authorization Authority','oad-one','one'),
            r.AuthorizationRequest(cls.read,sha(cls.payload),context),'authorized','declared-allowed')
        cls.disclosure=r.Disclosure(f.f.SCENARIO,cls.read,anchor('scenario-disclosure-policy'),('named-recipient-only',),'allowed')
        cls.selection=r.Selection(cls.read,cls.classes,cls.handling,cls.authorization,cls.disclosure)

    @classmethod
    def classification(cls,index):
        subject=anchor('data-subject')
        evidence=r.Evidence(anchor('evidence-'+str(index)),anchor('data-evidence-issuer'),subject,cls.target,r.REPRESENTATION)
        request=r.ClassificationRequest(subject,cls.target,cls.cut,
            tuple(anchor(name) for name in ('data-business','data-client','data-tenant','data-principal')),
            anchor('data-owner'),(anchor('data-provenance'),),r.REPRESENTATION,anchor('classifier-policy'),anchor('class-registry'),
            (evidence,),('scope','representation'),'classification-request-'+str(index),'expected_absence',None)
        return r.Classification(r.Issued('Data Classification Authority','dcd-'+str(index),'one'),request,'classified',
            (anchor('class-'+str(index),'class.registry'),),'declared-classified')

    @staticmethod
    def dcd_ref(value):
        return anchor('unused') if value is None else r.q.Anchor('Data Classification Authority',value.identity.identity,value.identity.revision,
            sha(jcs_ascii(dict(profile='scenario-native-read-binding-v1',kind='DataClassificationDecision',content=wire(value),request_payload_digest=sha(jcs_ascii(wire(value.request)))))))

    @staticmethod
    def dhd_ref(value):
        return r.q.Anchor('Data Handling Authority',value.identity.identity,value.identity.revision,
            sha(jcs_ascii(dict(profile='scenario-native-read-binding-v1',kind='DataHandlingDecision',content=wire(value),request_payload_digest=sha(jcs_ascii(wire(value.request)))))))

    @classmethod
    def handling_for(cls,classes,outcome='allowed'):
        coverage=(r.Coverage(cls.target,r.REPRESENTATION,tuple(r.Classified(cls.dcd_ref(item),item.outputs) for item in classes)),)
        predicates=tuple(r.Predicate(kind,'applicable',anchor(kind+'-rule'),(anchor(kind+'-source'),),coverage,'allowed')
                         for kind in ('privacy','lifecycle','export','content_safety'))
        request=r.HandlingRequest(cls.read,anchor('handling-policy'),'handling-request','expected_absence',None,coverage,predicates)
        return r.Handling(r.Issued('Data Handling Authority','dhd-one','one'),request,outcome,'declared-handled')

    def args(self):
        return dict(native_inputs=dict(self.native),actual_read=self.read,actual_classifications=self.classes,
                    actual_handling=self.handling,actual_authorization=self.authorization,actual_disclosure=self.disclosure,expected=self.selection)

    def test_complete_chain_calls_native_and_hashes_full_original_payload(self):
        with patch.object(r.n,'compare',wraps=r.n.compare) as call:out=r.bind(**self.args())
        self.assertEqual(call.call_count,1);self.assertEqual(r.payload(self.read),self.payload)
        self.assertEqual(out.payload_digest,sha(self.payload));self.assertEqual(out.classification_digests,tuple(self.dcd_ref(item).digest for item in self.classes))
        self.assertEqual(out.handling_digest,self.dhd_ref(self.handling).digest)
        self.assertEqual(out.authorization_digest,sha(jcs_ascii(dict(profile='scenario-native-read-binding-v1',kind='OperationAuthorizationDecision',content=wire(self.authorization)))))
        self.assertEqual(out.missing,());self.assertEqual(out.blocked_by,())
        self.assertNotEqual(self.classes[0].request.owner,self.scope.actor)
        self.assertNotEqual(self.classes[0].request.lineage,self.scope.lineage)

    def test_complete_oad_context_declares_capability_and_lifecycle_dimensions(self):
        out=r.bind(**self.args())
        self.assertEqual(out.missing,())
        for name in ('capability_port','capability_profile','lifecycle_inputs'):
            self.assertIn(name,vars(self.authorization.request.context))

    def test_capability_profile_and_lifecycle_missing_drift_or_fork_never_pass(self):
        context=self.authorization.request.context
        for name,value in (('capability_port',anchor('different-port')),('capability_profile',anchor('different-profile')),
                           ('lifecycle_inputs',(anchor('different-lifecycle'),))):
            changed=replace(self.authorization,request=replace(self.authorization.request,context=replace(context,**{name:value})))
            args=self.args();args['actual_authorization']=changed
            with self.subTest(name=name),self.assertRaises(r.s.Rejection):r.bind(**args)
        for name,value in (('capability_port',None),('capability_profile',None),('lifecycle_inputs',()),
                           ('lifecycle_inputs',context.lifecycle_inputs*2),('lifecycle_inputs',list(context.lifecycle_inputs))):
            changed=replace(self.authorization,request=replace(self.authorization.request,context=replace(context,**{name:value})))
            with self.subTest(name=name,value=value),self.assertRaises(r.s.Rejection):r._authorization(changed)
        known=context.lifecycle_inputs[0]
        fork=replace(known,digest=sha(b'forked-lifecycle'))
        changed=replace(self.authorization,request=replace(self.authorization.request,
            context=replace(context,sources=(fork,))))
        args=self.args();args.update(actual_authorization=changed,expected=replace(self.selection,authorization=changed))
        with self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_each_reader_scope_dimension_remains_independently_bound(self):
        for name in ('actor','lineage','query','consumer','occurrence','action','purpose','representation','destination','environment'):
            value=anchor('other') if name in ('actor','environment') else tuple(anchor(n) for n in ('b','c','t','p')) if name=='lineage' else 'other'
            args=self.args();args['actual_read']=replace(self.read,scope=replace(self.scope,**{name:value}))
            with self.subTest(name=name),self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_cut_closure_or_exact_scenario_cannot_drift(self):
        for name,value in [('source_cut',anchor('other-cut',f.f.SCENARIO)),('closure_digest',sha(b'other')),
                           ('scenario',replace(self.target,revision='newer'))]:
            args=self.args();args['actual_read']=replace(self.read,**{name:value})
            with self.subTest(name=name),self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_classification_sequence_outputs_or_evidence_cannot_be_substituted(self):
        first=self.classes[0]
        changes=(tuple(reversed(self.classes)),(replace(first,outputs=(anchor('other-class'),)),self.classes[1]),
                 (replace(first,request=replace(first.request,evidence=tuple(reversed(first.request.evidence))+(first.request.evidence[0],))),self.classes[1]))
        for changed in changes:
            args=self.args();args['actual_classifications']=changed
            with self.subTest(classes=changed),self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_evidence_subject_source_representation_and_duplicate_identity_reject(self):
        first=self.classes[0];evidence=first.request.evidence[0]
        changed_items=(replace(evidence,subject=anchor('reader')),replace(evidence,source=replace(self.target,revision='other')),
                       replace(evidence,representation='metadata'),replace(evidence,reference=replace(evidence.reference,revision='two')))
        for item in changed_items:
            records=(item,) if item.reference.revision!='two' else (evidence,item)
            changed=replace(first,request=replace(first.request,evidence=records))
            with self.subTest(item=item),self.assertRaises(r.s.Rejection):r.classification_ref(changed)

    def test_duplicate_or_unresolved_output_never_becomes_allowed_classification(self):
        first=self.classes[0]
        for changed in (replace(first,outputs=first.outputs*2),replace(first,outcome='unresolved'),replace(first,outputs=()),
                        replace(first,outcome='unknown')):
            with self.subTest(value=changed),self.assertRaises(r.s.Rejection):r.classification_ref(changed)

    def test_predicates_bind_same_complete_classification_sequence(self):
        request=self.handling.request;predicate=request.predicates[0]
        changed=(replace(request,predicates=request.predicates[1:]),
                 replace(request,predicates=tuple(reversed(request.predicates))),
                 replace(request,predicates=(replace(predicate,coverage=()),)+request.predicates[1:]),
                 replace(request,predicates=(replace(predicate,coverage=(replace(request.coverage[0],classifications=tuple(reversed(request.coverage[0].classifications))),)),)+request.predicates[1:]),
                 replace(request,predicates=(replace(predicate,applicability='unresolved'),)+request.predicates[1:]))
        for value in changed:
            with self.subTest(request=value),self.assertRaises(r.s.Rejection):r.handling_ref(replace(self.handling,request=value))

    def test_native_nonallowed_handling_cannot_support_authorized_oad(self):
        for outcome in ('denied','unresolved'):
            handling=replace(self.handling,outcome=outcome)
            authorization=replace(self.authorization,request=replace(self.authorization.request,
                context=replace(self.authorization.request.context,handling=self.dhd_ref(handling))))
            args=self.args();args.update(actual_handling=handling,actual_authorization=authorization,
                expected=replace(self.selection,handling=handling,authorization=authorization))
            with self.subTest(outcome=outcome),self.assertRaises(r.s.Rejection):r.bind(**args)

    def empty_output_handling(self,outcome,predicate_outcome):
        coverage=(replace(self.handling.request.coverage[0],classifications=tuple(
            replace(item,outputs=()) for item in self.handling.request.coverage[0].classifications)),)
        predicates=tuple(replace(item,coverage=coverage,outcome=predicate_outcome) for item in self.handling.request.predicates)
        return replace(self.handling,outcome=outcome,request=replace(self.handling.request,coverage=coverage,predicates=predicates))

    def test_missing_both_dcds_cannot_hide_allowed_empty_output_coverage(self):
        handling=self.empty_output_handling('allowed','allowed')
        authorization=replace(self.authorization,request=replace(self.authorization.request,
            context=replace(self.authorization.request.context,handling=self.dhd_ref(handling))))
        args=self.args();args.update(actual_classifications=None,actual_handling=handling,actual_authorization=authorization,
            expected=replace(self.selection,classifications=None,handling=handling,authorization=authorization))
        with self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_nonpositive_handling_does_not_hide_allowed_predicate_empty_outputs(self):
        with self.assertRaises(r.s.Rejection):r.handling_ref(self.empty_output_handling('denied','allowed'))

    def test_nonpositive_empty_output_declarations_remain_representable(self):
        for outcome,authorization_outcome in (('denied','denied'),('unresolved','unresolved')):
            handling=self.empty_output_handling(outcome,outcome)
            authorization=replace(self.authorization,outcome=authorization_outcome,request=replace(self.authorization.request,
                context=replace(self.authorization.request.context,handling=self.dhd_ref(handling))))
            args=self.args();args.update(actual_classifications=None,actual_handling=handling,actual_authorization=authorization,
                expected=replace(self.selection,classifications=None,handling=handling,authorization=authorization))
            out=r.bind(**args)
            self.assertIn('actual-classifications',out.missing)
            self.assertIn('actual-handling-'+outcome,out.blocked_by)
            self.assertFalse(out.read_authorized)

    def test_denied_source_disclosure_blocks_even_with_matching_authorized_oad(self):
        disclosure=replace(self.disclosure,outcome='denied');args=self.args()
        args.update(actual_disclosure=disclosure,expected=replace(self.selection,disclosure=disclosure))
        out=r.bind(**args);self.assertIn('actual-disclosure-denied',out.blocked_by);self.assertFalse(out.read_authorized)

    def test_missing_each_required_member_is_explicit_and_not_permission(self):
        for name in ('classifications','handling','authorization','disclosure'):
            args=self.args();args['actual_'+name]=None;out=r.bind(**args)
            self.assertIn('actual-'+name,out.missing);self.assertFalse(out.read_authorized)

    def test_missing_classification_does_not_hide_cross_side_known_digest_conflict(self):
        bad_class=replace(self.classes[0],reason='other-decision-body')
        bad_handling=self.handling_for((bad_class,self.classes[1]));args=self.args()
        args.update(actual_classifications=None,actual_handling=bad_handling,actual_authorization=None,
                    expected=replace(self.selection,handling=None,authorization=None))
        with self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_missing_handling_does_not_hide_known_oad_handling_conflict(self):
        bad=replace(self.authorization,request=replace(self.authorization.request,
            context=replace(self.authorization.request.context,handling=anchor('other','Data Handling Authority'))))
        args=self.args();args.update(actual_handling=None,actual_authorization=bad,expected=replace(self.selection,authorization=None))
        with self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_oad_body_payload_context_and_identity_are_independently_selected(self):
        request=self.authorization.request;context=request.context
        for value in (replace(self.authorization,reason='other'),replace(self.authorization,identity=replace(self.authorization.identity,owner='service-actor')),
                      replace(self.authorization,request=replace(request,payload_digest=sha(b'partial-inspection'))),
                      replace(self.authorization,request=replace(request,context=replace(context,workorder=anchor('other-workorder'))))):
            args=self.args();args['actual_authorization']=value
            with self.subTest(value=value),self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_source_disclosure_scope_or_owner_cannot_borrow_oad_ab(self):
        for value in (replace(self.disclosure,owner='BP03 Authorization Authority'),
                      replace(self.disclosure,read=replace(self.read,scope=replace(self.scope,representation='exact-oad-B')))):
            args=self.args();args['actual_disclosure']=value
            with self.subTest(value=value),self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_classification_data_owner_and_governance_fields_have_full_body_digests(self):
        value=self.classes[0]
        for name in ('subject','owner','classifier_policy','registry'):
            changed=replace(value,request=replace(value.request,**{name:anchor('different-'+name)}))
            args=self.args();args['actual_classifications']=(changed,self.classes[1])
            with self.subTest(name=name),self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_first_issuance_and_current_predecessor_are_explicit(self):
        value=self.classes[0]
        for request in (replace(value.request,predecessor=anchor('old','Data Classification Authority')),
                        replace(value.request,comparison='expected_current'),
                        replace(value.request,comparison='expected_current',predecessor=anchor('old','Data Handling Authority'))):
            with self.subTest(request=request),self.assertRaises(r.s.Rejection):r.classification_ref(replace(value,request=request))

    def test_wrong_types_duplicates_and_budgets_fail_closed(self):
        first=self.classes[0]
        for value in (replace(first,outputs=list(first.outputs)),replace(first,reason='X'*201),
                      replace(first,request=replace(first.request,evidence=first.request.evidence*17))):
            with self.subTest(value=value),self.assertRaises(r.s.Rejection):r.classification_ref(value)
        args=self.args();args['actual_classifications']=self.classes*2
        with self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_known_source_reference_fork_rejects_across_independent_frames(self):
        context=self.authorization.request.context;known=self.classes[0].request.classifier_policy
        bad=replace(known,digest=sha(b'fork'));authorization=replace(self.authorization,
            request=replace(self.authorization.request,context=replace(context,sources=(bad,))))
        args=self.args();args.update(actual_authorization=authorization,expected=replace(self.selection,authorization=authorization))
        with self.assertRaises(r.s.Rejection):r.bind(**args)

    def test_replay_and_caller_outcomes_never_refresh_any_permission(self):
        first=r.bind(**self.args());again=r.bind(**self.args());self.assertEqual(first,again)
        self.assertTrue(first.unresolved)
        for name in ('source_authenticated','source_current','read_authorized','use_authorized','witness_execution','witness_passed','gate_passed'):
            self.assertFalse(getattr(first,name))
        with self.assertRaises(FrozenInstanceError):first.read_authorized=True
        self.assertIn('complete_grants_approval_credential_and_current_decisions',first.unproven)


if __name__=='__main__':unittest.main()
