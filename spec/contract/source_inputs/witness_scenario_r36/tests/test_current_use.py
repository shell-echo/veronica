"""Original-current task declarations only, never real current proof execution."""
from dataclasses import FrozenInstanceError, replace
import json
import unittest
from unittest.mock import patch

import current_use as p
import test_read_binding as f
from test_source import anchor, anchor_wire


class CurrentUseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f.ReadBindingTests.setUpClass();cls.fixture=f.ReadBindingTests()
        cls.read_inputs=cls.fixture.args()
        native_use=cls.fixture.fixture.use_arguments()
        cls.use=replace(native_use['actual_use'],consumer=cls.fixture.scope.consumer,occurrence=cls.fixture.scope.occurrence)
        cls.time=p.w.TimeClaim(cls.use,1794052800)
        cls.bindings={role:p.Binding(role,anchor(role+'-source',owner),anchor(role+'-authority-context',owner),
            role+'-original-slot',anchor(role+'-governance-policy'),'epoch-one',anchor(role+'-material',owner),
            'material-one',bytes(range(32)),anchor(role+'-approved-mechanism')) for role,owner in p.OWNERS.items()}
        cls.cuts={role:anchor(role+'-current-cut',owner) for role,owner in p.OWNERS.items()}
        cls.facts={'handling':cls.fixture.dhd_ref(cls.fixture.handling),
            'authorization':p.q.Anchor('BP03 Authorization Authority','oad-one','one',f.sha(f.jcs_ascii(dict(
                profile='scenario-native-read-binding-v1',kind='OperationAuthorizationDecision',content=f.wire(cls.fixture.authorization)))))}
        cls.responses={role:p.Response(cls.bindings[role],cls.facts[role],cls.cuts[role],f.sha(cls.fixture.payload),cls.use,'current',()) for role in p.OWNERS}
        cls.signatures={role:b'S'*64 for role in p.OWNERS}  # shape only; not valid signatures

    def args(self):
        return dict(read_inputs=dict(self.read_inputs),expected_use=self.use,actual_use=self.use,time_claim=self.time,
            expected_bindings=dict(self.bindings),expected_cuts=dict(self.cuts),responses=dict(self.responses),signatures=dict(self.signatures))

    def expected_message(self,role):
        b=self.bindings[role];response=self.responses[role]
        return f.jcs_ascii(dict(profile='scenario-original-decision-current-ed25519-jcs-v1',
            binding=dict(role=role,source_boundary=anchor_wire(b.source_boundary),authority_context=anchor_wire(b.authority_context),
                slot=b.slot,governance_policy=anchor_wire(b.governance_policy),governance_epoch=b.governance_epoch,
                material_revision=anchor_wire(b.material_revision),material_epoch=b.material_epoch,
                public_key_digest=f.sha(bytes(range(32))),mechanism_artifact=anchor_wire(b.mechanism_artifact)),
            fact=anchor_wire(self.facts[role]),source_cut=anchor_wire(self.cuts[role]),read_payload_digest=f.sha(self.fixture.payload),
            use=f.wire(self.use),time_tick=1794052800,disposition='current',restrictions=[]))

    def test_complete_read_window_and_original_owner_views_produce_exact_tasks(self):
        with patch.object(p.r,'bind',wraps=p.r.bind) as read_call,patch.object(p.n,'assess',wraps=p.n.assess) as use_call:
            out=p.prepare(**self.args())
        self.assertEqual(read_call.call_count,1);self.assertEqual(use_call.call_count,1)
        self.assertEqual(out.missing,());self.assertEqual(out.blocked_by,())
        self.assertEqual(out.window.window_relation,'inside-declared-window')
        self.assertEqual(tuple(task.role for task in out.tasks),('handling','authorization'))
        for task in out.tasks:
            self.assertEqual(task.fact,self.facts[task.role]);self.assertEqual(task.verification.message,self.expected_message(task.role))
            self.assertEqual(task.verification.algorithm,'Ed25519');self.assertEqual(task.verification.signature,b'S'*64)

    def test_response_cannot_select_owner_context_slot_material_or_mechanism(self):
        role='authorization';binding=self.bindings[role]
        changes=dict(role='scenario',source_boundary=anchor('wrong'),authority_context=anchor('wrong'),slot='different-slot',
            governance_policy=anchor('different-policy'),governance_epoch='new-epoch',material_revision=anchor('different-material'),
            material_epoch='new-material-epoch',public_key=b'X'*32,mechanism_artifact=anchor('different-verifier'))
        for name,value in changes.items():
            args=self.args();args['responses'][role]=replace(self.responses[role],binding=replace(binding,**{name:value}))
            with self.subTest(name=name),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_each_response_exact_fact_cut_payload_and_use_binding_is_required(self):
        role='handling';response=self.responses[role]
        for name,value in (('fact',replace(self.facts[role],digest=f.sha(b'other-body'))),
                           ('source_cut',anchor('other-cut',p.r.HANDLER)),('read_payload_digest',f.sha(b'other-read')),
                           ('use',replace(self.use,occurrence='other-occurrence')),('use',replace(self.use,phase='assessment'))):
            args=self.args();args['responses'][role]=replace(response,**{name:value})
            with self.subTest(name=name,value=value),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_missing_signature_or_material_cannot_mask_known_cut_conflict(self):
        args=self.args();role='authorization';binding=replace(self.bindings[role],public_key=None,mechanism_artifact=None)
        args['expected_bindings'][role]=binding
        args['responses'][role]=replace(self.responses[role],binding=binding,source_cut=anchor('other-cut',p.r.AUTHORIZER))
        args['signatures'][role]=None
        with self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_unknown_cut_material_mechanism_or_signature_has_no_complete_task(self):
        for missing in ('cut','public_key','mechanism_artifact','signature','response'):
            args=self.args();role='handling'
            if missing=='cut':args['expected_cuts'][role]=None
            elif missing=='signature':args['signatures'][role]=None
            elif missing=='response':args['responses'][role]=None
            else:
                binding=replace(self.bindings[role],**{missing:None});args['expected_bindings'][role]=binding
                args['responses'][role]=replace(self.responses[role],binding=binding)
            out=p.prepare(**args)
            self.assertEqual(tuple(task.role for task in out.tasks),('authorization',))
            self.assertTrue(any(name.startswith('handling-') for name in out.missing));self.assertFalse(out.source_current)

    def test_denied_unknown_revoked_expired_or_superseded_original_view_blocks(self):
        for disposition in ('denied','unknown','revoked','expired','superseded'):
            args=self.args();args['responses']['authorization']=replace(self.responses['authorization'],disposition=disposition)
            out=p.prepare(**args);self.assertIn('authorization-'+disposition,out.blocked_by);self.assertFalse(out.use_authorized)

    def test_actual_consumer_and_occurrence_cannot_borrow_lawful_read_claim(self):
        for name in ('consumer','occurrence'):
            use=replace(self.use,**{name:'other'});args=self.args()
            args.update(expected_use=use,actual_use=use,time_claim=p.w.TimeClaim(use,self.time.tick))
            args['responses']={role:replace(response,use=use) for role,response in self.responses.items()}
            with self.subTest(name=name),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_time_sample_and_phase_cannot_reuse_a_current_task_from_another_use(self):
        for use in (replace(self.use,time_sample='different-sample'),replace(self.use,phase='proof-consumption')):
            args=self.args();args.update(expected_use=use,actual_use=use,time_claim=p.w.TimeClaim(use,self.time.tick))
            with self.subTest(use=use),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_expiry_blocks_new_use_but_does_not_rewrite_historical_read(self):
        args=self.args();args['time_claim']=p.w.TimeClaim(self.use,1794096001)
        out=p.prepare(**args);self.assertIn('new-use-after-declared-window',out.blocked_by)
        use=replace(self.use,phase='historical-comparison');args=self.args()
        args.update(expected_use=use,actual_use=use,time_claim=p.w.TimeClaim(use,1794096001))
        args['responses']={role:replace(response,use=use) for role,response in self.responses.items()}
        out=p.prepare(**args);self.assertIsNone(out.window.new_use_window_block)
        self.assertFalse(out.window.historical_outcomes_rewritten);self.assertFalse(out.read_authorized)
        self.assertEqual(out.window.window_relation,'after-declared-window')

    def test_missing_both_original_decisions_never_lets_response_choose_expected_fact(self):
        args=self.args();read=args['read_inputs'];read['actual_handling']=None
        read['actual_authorization']=None;read['expected']=replace(read['expected'],handling=None,authorization=None)
        out=p.prepare(**args);self.assertEqual(out.tasks,())
        self.assertIn('handling-independent-whole-decision',out.missing)
        self.assertIn('authorization-independent-whole-decision',out.missing)

    def test_unknown_roles_and_scenario_own_current_are_rejected(self):
        for name in ('expected_bindings','expected_cuts','responses','signatures'):
            args=self.args();args[name]['scenario']=None
            with self.subTest(name=name),self.assertRaises(p.s.Rejection):p.prepare(**args)
        args=self.args();args['expected_bindings'].pop('handling')
        with self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_composition_maps_are_bounded_before_expansion(self):
        args=self.args();args['read_inputs']['verified']=True
        with self.assertRaises(p.s.Rejection):p.prepare(**args)
        args=self.args();args['expected_bindings']=list(self.bindings.values())
        with self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_wrong_types_signature_shape_and_unrecognized_disposition_fail_closed(self):
        for value in (b'S'*63,'S'*64,True):
            args=self.args();args['signatures']['handling']=value
            with self.subTest(value=value),self.assertRaises(p.s.Rejection):p.prepare(**args)
        for value in ('verified',True):
            args=self.args();args['responses']['handling']=replace(self.responses['handling'],disposition=value)
            with self.subTest(value=value),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_governance_known_version_fork_rejects_even_when_same_bytes_elsewhere(self):
        args=self.args();role='handling';known=self.fixture.handling.request.policy
        binding=replace(self.bindings[role],governance_policy=replace(known,digest=f.sha(b'fork')))
        args['expected_bindings'][role]=binding;args['responses'][role]=replace(self.responses[role],binding=binding)
        with self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_actual_only_classification_or_disclosure_cannot_hide_governance_fork(self):
        for field,known in (('classifications',self.fixture.classes[0].request.classifier_policy),
                            ('disclosure',self.fixture.disclosure.policy)):
            args=self.args();read=args['read_inputs']
            read['expected']=replace(read['expected'],**{field:None})
            binding=replace(self.bindings['handling'],governance_policy=replace(known,digest=f.sha(b'known-fork')))
            args['expected_bindings']['handling']=binding
            args['responses']['handling']=replace(self.responses['handling'],binding=binding)
            with self.subTest(actual_only=field),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_missing_responses_do_not_hide_derived_dcd_dhd_or_oad_whole_ref_fork(self):
        known_refs=(('classification',self.fixture.dcd_ref(self.fixture.classes[0])),
                    ('handling',self.facts['handling']),('authorization',self.facts['authorization']))
        for kind,known in known_refs:
            args=self.args();read=args['read_inputs']
            absent=('handling','authorization') if kind=='classification' else ('authorization',) if kind=='handling' else ('handling',)
            for name in absent:read['actual_'+name]=None
            read['expected']=replace(read['expected'],**{name:None for name in absent})
            binding=replace(self.bindings['handling'],governance_policy=replace(known,digest=f.sha(b'derived-fork')))
            args['expected_bindings']['handling']=binding
            args['responses']={};args['signatures']={}
            with self.subTest(whole_ref=kind),self.assertRaises(p.s.Rejection):p.prepare(**args)

    def test_random_signatures_and_exact_replay_never_authenticate_current_or_use(self):
        first=p.prepare(**self.args());second=p.prepare(**self.args());self.assertEqual(first,second)
        self.assertTrue(first.unresolved)
        for name in ('source_authenticated','source_current','read_authorized','use_authorized','witness_execution','witness_passed','gate_passed'):
            self.assertFalse(getattr(first,name))
        with self.assertRaises(FrozenInstanceError):first.source_current=True
        self.assertIn('approved_mechanism_and_actual_signature_verification',first.unproven)


if __name__=='__main__':unittest.main()
