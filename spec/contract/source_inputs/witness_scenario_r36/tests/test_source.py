"""Independent source task/message expectations; no signature verification runs."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import json
import unittest
from unittest.mock import patch

import source as p
import test_native as fixture


def anchor(name, owner='original.owner'):
    return p.Anchor(owner, name, 'one', fixture.f.sha(name.encode()))


def anchor_wire(value):
    return dict(owner=value.owner,identity=value.identity,revision=value.revision,digest=value.digest)


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.NativeTests.setUpClass()
        cls.fixture=fixture.NativeTests()
        cls.native=cls.fixture.arguments()
        cls.key=cls.native['expected_key']
        cls.binding=p.Binding('scenario-source-ed25519-jcs-v1',cls.key,
            anchor('scenario-source',fixture.f.SCENARIO),anchor('policy'), 'governance-epoch-one',
            anchor('material'), 'material-epoch-one', bytes(range(32)),anchor('verifier-artifact'))
        cls.request=p.Request(anchor('reader'),tuple(anchor(n) for n in ('business','client','tenant','principal')),
            'query-one','consumer-one','occurrence-one','read-scenario','witness-design',
            'complete-scenario','destination-one',anchor('environment'))
        cls.cut=anchor('committed-source-cut',fixture.f.SCENARIO)
        cls.response=p.Response(cls.binding,cls.request,cls.native['expected_ref'],cls.cut,('restricted-field',),('unknown-source-policy',))
        cls.signature=b'S'*64  # Deliberately NOT a valid signature assertion.

    def args(self):
        return dict(native_inputs=dict(self.native),expected_binding=self.binding,actual_binding=self.binding,
                    expected_request=self.request,actual_request=self.request,expected_cut=self.cut,
                    response=self.response,signature=self.signature)

    def independent_message(self):
        # Independently assemble the exact selected domain message. ASCII fixture
        # keys/values make RFC8785 byte expectations equal this stdlib JSON framing.
        b=self.binding;r=self.request;ref=self.native['expected_ref']
        value=dict(profile='scenario-source-ed25519-jcs-v1',binding=dict(profile=b.profile,
            scenario_key=dict(authority=fixture.f.SCENARIO,identity=dict(space='fixture.design',namespace_owner=fixture.f.SCENARIO,local_identity='planned-scenario')),
            source_boundary=anchor_wire(b.source_boundary),trust_policy=anchor_wire(b.trust_policy),
            governance_epoch=b.governance_epoch,material_revision=anchor_wire(b.material_revision),material_epoch=b.material_epoch,
            public_key_digest=fixture.f.sha(bytes(range(32))),mechanism_artifact=anchor_wire(b.mechanism_artifact)),
            request=dict(actor=anchor_wire(r.actor),lineage=[anchor_wire(a) for a in r.lineage],
            query='query-one',consumer='consumer-one',occurrence='occurrence-one',action='read-scenario',purpose='witness-design',
            representation='complete-scenario',destination='destination-one',environment=anchor_wire(r.environment)),
            scenario=dict(type='WitnessScenarioRevision',issuer=fixture.f.SCENARIO,
            identity=dict(space='fixture.design',namespace_owner=fixture.f.SCENARIO,local_identity='planned-scenario'),revision='one',digest=ref.digest),
            source_cut=anchor_wire(self.cut),restrictions=['restricted-field'],gaps=['unknown-source-policy'],
            native=dict(root=ref.digest,branches=[fixture.f.sha(b) for b in self.native['branch_contents']],
                        rows=[fixture.f.sha(row) for row in self.native['row_contents']]))
        return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()

    def test_complete_native_and_independent_binding_produce_exact_verification_task(self):
        with patch.object(p.n,'compare',wraps=p.n.compare) as call:plan=p.prepare(**self.args())
        self.assertEqual(call.call_count,1)
        self.assertEqual(plan.message,self.independent_message())
        self.assertEqual(plan.task,p.VerificationTask(anchor('verifier-artifact'),'Ed25519',bytes(range(32)),plan.message,b'S'*64))
        self.assertEqual(plan.missing,())
        self.assertTrue(plan.unresolved);self.assertFalse(plan.source_authenticated)

    def test_each_source_binding_dimension_is_independently_selected(self):
        changes=dict(profile='other-profile',scenario_key=replace(self.key,identity=replace(self.key.identity,local_identity='other')),
                     source_boundary=anchor('other',fixture.f.SCENARIO),trust_policy=anchor('other'),
                     governance_epoch='two',material_revision=anchor('other'),material_epoch='two',
                     public_key=b'X'*32,mechanism_artifact=anchor('other'))
        for field,value in changes.items():
            args=self.args();args['actual_binding']=replace(self.binding,**{field:value})
            with self.subTest(field=field),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_each_request_dimension_cannot_borrow_another_occurrence_or_actor(self):
        for field in ('actor','lineage','query','consumer','occurrence','action','purpose','representation','destination','environment'):
            value=anchor('other') if field in ('actor','environment') else tuple(anchor(n) for n in ('b','c','t','p')) if field=='lineage' else 'other'
            args=self.args();args['actual_request']=replace(self.request,**{field:value})
            with self.subTest(field=field),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_response_cannot_choose_trust_material_mechanism_request_or_scenario(self):
        changes=dict(binding=replace(self.binding,public_key=b'X'*32),request=replace(self.request,consumer='other'),
                     scenario=replace(self.native['expected_ref'],revision='two'),source_cut=anchor('other',fixture.f.SCENARIO))
        for field,value in changes.items():
            args=self.args();args['response']=replace(self.response,**{field:value})
            with self.subTest(field=field),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_no_blueprint_tuple_or_self_label_can_supply_original_owner(self):
        for field in ('source_boundary',):
            binding=replace(self.binding,**{field:anchor('blueprint-record','veronica-repository-owner')})
            args=self.args();args.update(expected_binding=binding,actual_binding=binding,response=replace(self.response,binding=binding))
            with self.assertRaises(p.s.Rejection):p.prepare(**args)
        args=self.args();args['response']=replace(self.response,source_cut=anchor('self-signed','caller'))
        with self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_missing_material_mechanism_cut_signature_stay_explicit_unknown(self):
        for missing in ('public-key','mechanism-artifact','independent-source-cut','signature'):
            args=self.args()
            if missing in ('public-key','mechanism-artifact'):
                binding=replace(self.binding,**{('public_key' if missing=='public-key' else 'mechanism_artifact'):None})
                args.update(expected_binding=binding,actual_binding=binding,response=replace(self.response,binding=binding))
            elif missing=='independent-source-cut':args['expected_cut']=None
            else:args['signature']=None
            result=p.prepare(**args)
            self.assertEqual(result.missing,(missing,));self.assertIsNone(result.task);self.assertTrue(result.unresolved)
        args=self.args();binding=replace(self.binding,public_key=None,mechanism_artifact=None)
        args.update(expected_binding=binding,actual_binding=binding,response=replace(self.response,binding=binding),expected_cut=None,signature=None)
        self.assertEqual(p.prepare(**args).missing,('independent-source-cut','public-key','mechanism-artifact','signature'))

    def test_known_conflicts_are_not_hidden_by_missing_inputs(self):
        args=self.args();args['signature']=None;args['expected_cut']=None
        args['response']=replace(self.response,request=replace(self.request,occurrence='other'))
        with self.assertRaises(p.s.Rejection):p.prepare(**args)
        args=self.args();binding=replace(self.binding,public_key=None)
        args.update(expected_binding=binding,actual_binding=binding,response=replace(self.response,binding=binding,source_cut=anchor('other',fixture.f.SCENARIO)))
        with self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_root_and_member_closure_is_checked_before_any_task(self):
        for field in ('branch_contents','row_contents','expected_branches','expected_rows'):
            args=self.args();args['native_inputs'][field]=()
            with self.subTest(field=field),self.assertRaises(p.n.n.b.Rejection):p.prepare(**args)
        args=self.args();root=deepcopy(self.fixture.root);root['sampling']['seeds'][0]=29
        args['native_inputs']=self.fixture.arguments(root)
        with self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_cut_epoch_and_restriction_changes_bind_distinct_messages(self):
        original=p.prepare(**self.args()).message
        for change in ('cut','epoch','material-epoch','restrictions','gaps'):
            args=self.args()
            if change=='cut':args.update(expected_cut=anchor('cut-two',fixture.f.SCENARIO),response=replace(self.response,source_cut=anchor('cut-two',fixture.f.SCENARIO)))
            elif change in ('epoch','material-epoch'):
                binding=replace(self.binding,**{('governance_epoch' if change=='epoch' else 'material_epoch'):'two'})
                args.update(expected_binding=binding,actual_binding=binding,response=replace(self.response,binding=binding))
            else:args['response']=replace(self.response,**{change:('other',)})
            with self.subTest(change=change):self.assertNotEqual(p.prepare(**args).message,original)

    def test_signature_shape_and_public_key_shape_strict_no_coercion(self):
        for signature in (b'X'*63,b'X'*65,bytearray(b'X'*64),'X'*64,True):
            args=self.args();args['signature']=signature
            with self.subTest(kind=type(signature)),self.assertRaises(p.s.Rejection):p.prepare(**args)
        for material in (b'X'*31,b'X'*33,bytearray(b'X'*32),'X'*32,True):
            args=self.args();args['actual_binding']=replace(self.binding,public_key=material)
            with self.subTest(kind=type(material)),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_arbitrary_shaped_signature_never_becomes_a_verification_result(self):
        one=p.prepare(**self.args());args=self.args();args['signature']=b'Z'*64;two=p.prepare(**args)
        self.assertEqual(one.message,two.message);self.assertNotEqual(one.task.signature,two.task.signature)
        self.assertFalse(one.source_authenticated);self.assertFalse(two.source_authenticated)
        with self.assertRaises(TypeError):p.prepare(**self.args(),verified=True)
        with self.assertRaises(TypeError):p.prepare(**self.args(),verify=lambda *args:True)

    def test_strict_anchors_lineage_labels_and_unicode(self):
        for change in ('anchor','lineage-list','lineage-missing','label-list','label-duplicate','label-oversize','nfc','control'):
            args=self.args()
            if change=='anchor':args['actual_request']=replace(self.request,actor=replace(self.request.actor,digest='sha256:bad'))
            elif change=='lineage-list':args['actual_request']=replace(self.request,lineage=list(self.request.lineage))
            elif change=='lineage-missing':args['actual_request']=replace(self.request,lineage=self.request.lineage[:-1])
            elif change=='label-list':args['response']=replace(self.response,gaps=[])
            elif change=='label-duplicate':args['response']=replace(self.response,gaps=('one','one'))
            elif change=='label-oversize':args['response']=replace(self.response,gaps=tuple(str(i) for i in range(17)))
            elif change=='nfc':args['actual_request']=replace(self.request,purpose='e\u0301')
            else:args['actual_request']=replace(self.request,purpose='a\nb')
            with self.subTest(change=change),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_replay_frozen_values_and_all_seven_flags_remain_false(self):
        plan=p.prepare(**self.args());self.assertEqual(plan,p.prepare(**self.args()))
        for value in (plan,plan.selection):
            self.assertTrue(value.unresolved)
            for field in ('source_authenticated','source_current','read_authorized','use_authorized','witness_execution','witness_passed','gate_passed'):
                self.assertFalse(getattr(value,field))
        with self.assertRaises(FrozenInstanceError):plan.source_authenticated=True
        with self.assertRaises(FrozenInstanceError):plan.task.signature=b'Z'*64


if __name__=='__main__':unittest.main()
