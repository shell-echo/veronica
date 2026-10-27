"""Untrusted spawn proposal and independent Ref expectations, never actual state/auth."""
import copy
import unittest
from unittest.mock import patch
import grant_read as c
from fixtures import AUTH, grant, identity, recut, reply, source, unknown
from test_grant_values import bundle as value_bundle, expectation
from test_grant_proposal import initial_bundle, rebuild, recut_proposal

BP01 = 'BP01 Execution Authority'


def spawn_bundle(kind='child', *, size=None, proposal_change=None, body_change=None, basis_change=None, ancestor_change=None):
    q,_,bodies,_ = value_bundle(kind,size=size)
    if ancestor_change:
        for i,b in enumerate(bodies[:-1]):ancestor_change(b,i)
        q,_,_=rebuild(q,bodies)
    body=bodies[-1]
    parent=dict(type='AgentRun',authority=BP01,identity=dict(copy.deepcopy(body['direct_parent']),revision='current-7'),
                digest=c.digest(b'fixture-independent-expected-parent-version'))
    authorization=source('OperationAuthorizationDecision','parent-spawn-authorization',AUTH)
    command=source('fixture-source-spawn-command','spawn-command')
    p=dict(encoding='veronica-bp01-creation-proposal-jcs-v1',type='ExecutionCreationProposal',authority=BP01,
           identity=dict(identity('ExecutionCreationProposal','fixture-spawn-proposal',BP01),revision='1'),
           mode='spawn',lineage=copy.deepcopy(body['key']['lineage']),actor=copy.deepcopy(body['actor']),
           workorder=copy.deepcopy(body['key']['workorder']),root=copy.deepcopy(body['root']),parent=copy.deepcopy(body['direct_parent']),
           ancestors=copy.deepcopy(q['expected_ancestors']),
           targets={'child':dict(identity=copy.deepcopy(body['target']),purpose=body['purpose'],
                                 operation_boundary=body['operation_boundary'],bounds=copy.deepcopy(body['bounds']),comparison='expected_absence')},
           expected_parent_current=copy.deepcopy(parent),source_command=copy.deepcopy(command),source_cuts=[])
    if proposal_change:proposal_change(p)
    recut_proposal(p);raw=c.encode(p,'ExecutionCreationProposal')
    body['sources'].update(proposal=c.proposal_ref(raw),source_command=copy.deepcopy(command),
                           lineage_inputs=[copy.deepcopy(parent)],authorization_inputs=[copy.deepcopy(authorization)])
    if body_change:body_change(body)
    q,r,raws=rebuild(q,bodies)
    # Ref expectations come from independent fixture inputs, not the changed proposal/body.
    basis=dict(encoding='veronica-spawn-proposal-basis-jcs-v1',request_digest=c.digest(c.encode(q,'GrantReadQuery')),
               expected_parent_current=copy.deepcopy(parent),expected_spawn_authorization=copy.deepcopy(authorization))
    if basis_change:basis_change(basis)
    return q,r,bodies,raws,p,raw,basis,c.encode(basis,'SpawnProposalBasis')


def read(q,r,raws,proposal,basis):
    return c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),source_contents=raws,
                    value_expectations=[c.encode(expectation(q),'GrantValueExpectation')],
                    creation_proposal=proposal,spawn_basis=basis)


class SpawnProposalTests(unittest.TestCase):
    def test_child_and_deep_spawn_candidate_bindings_still_unverified(self):
        for kind in ('child','grandchild'):
            q,r,_,raws,p,raw,b,braw=spawn_bundle(kind)
            out=read(q,r,raws,raw,braw)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),
                             ('unresolved','grant-source-authentication-currentness-unproven','unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            self.assertEqual(c.decode(raw,'ExecutionCreationProposal'),p)
            self.assertEqual(c.decode(braw,'SpawnProposalBasis'),b)
            self.assertNotIn('authorized',out.__dict__)

    def test_parent_oad_is_outside_the_proposal_and_future_child_grant_not_required(self):
        q,r,_,raws,p,raw,b,braw=spawn_bundle()
        declared=c.native.declared_sources(p,c)
        self.assertNotIn(b['expected_spawn_authorization'],declared)
        self.assertNotIn(q['requested']['grant'],declared)
        self.assertNotIn('spawn_authorization',p)
        self.assertEqual(p['targets']['child']['comparison'],'expected_absence')
        self.assertEqual(read(q,r,raws,raw,braw).reason,'grant-source-authentication-currentness-unproven')

    def test_ancestor_creation_sources_need_not_match_child_proposal_or_command(self):
        def change(b,i):
            b['sources']['proposal']=source('ExecutionCreationProposal','ancestor-proposal-'+str(i),BP01)
            b['sources']['source_command']=source('fixture-old-command','ancestor-command-'+str(i))
        q,r,_,raws,_,raw,_,braw=spawn_bundle('grandchild',ancestor_change=change)
        self.assertEqual(read(q,r,raws[::-1],raw,braw).reason,'grant-source-authentication-currentness-unproven')

    def test_all_spawn_and_basis_fields_are_closed_and_required(self):
        *_,p,raw,b,braw=spawn_bundle()
        for kind,original,paths in [('ExecutionCreationProposal',p,[(),('targets',),('targets','child')]),('SpawnProposalBasis',b,[()])]:
            for path in paths:
                obj=original
                for k in path:obj=obj[k]
                for name in [*obj,'extra']:
                    v=copy.deepcopy(original);node=v
                    for k in path:node=node[k]
                    if name=='extra':node[name]='unsupported'
                    else:del node[name]
                    with self.subTest(kind=kind,path=path,name=name),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_modes_do_not_accept_each_others_fields_or_old_encoding(self):
        *_,p,_,_,_=spawn_bundle();*_,initial,_=initial_bundle()
        for v in (dict(p,admission={'gap':'not applicable here'}),dict(initial,parent=p['parent']),
                  dict(p,encoding='veronica-bp01-initial-creation-proposal-jcs-v1')):
            with self.subTest(mode=v['mode']),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_wrong_mode_cannot_be_used_for_child_with_even_matching_reference(self):
        *_,initial,raw=initial_bundle()
        def change(b):b['sources']['proposal']=c.proposal_ref(raw)
        q,r,_,raws,_,_,_,basis=spawn_bundle(body_change=change)
        with self.assertRaisesRegex(c.Rejection,'proposal-mode-binding'):read(q,r,raws,raw,basis)

    def test_initial_query_rejects_unused_spawn_basis(self):
        q,r,_,raws,_,raw=initial_bundle()
        with self.assertRaisesRegex(c.Rejection,'unexpected-spawn-basis'):
            read(q,r,raws,raw,b'malformed unused basis')

    def test_missing_basis_and_proposal_are_separate_unresolved_inputs(self):
        q,r,_,raws,_,raw,_,braw=spawn_bundle()
        self.assertEqual(read(q,r,raws,raw,None).reason,'missing-spawn-basis')
        self.assertEqual(read(q,r,raws,None,braw).reason,'missing-creation-proposal')
        with patch.object(c.proposals,'check',side_effect=AssertionError('no absent proposal to parse')):
            self.assertEqual(read(q,r,raws,None,None).reason,'missing-spawn-basis')
        with self.assertRaises(c.Rejection):read(q,r,raws,b'malformed',None)

    def test_present_proposal_known_conflicts_are_not_hidden_by_missing_basis(self):
        for fault in ('command','parent','proposal_ref','purpose'):
            def pchange(p):
                if fault=='command':p['source_command']['digest']=c.digest(b'other command')
                elif fault=='parent':p['expected_parent_current']['identity']['revision']='other'
            def bchange(b):
                if fault=='proposal_ref':b['sources']['proposal']['digest']=c.digest(b'other proposal')
                elif fault=='purpose':b['purpose']='other purpose'
            q,r,_,raws,_,raw,_,basis=spawn_bundle(proposal_change=pchange,body_change=bchange)
            for supplied in (None,basis):
                with self.subTest(fault=fault,basis=supplied is not None),self.assertRaises(c.Rejection):read(q,r,raws,raw,supplied)

    def test_known_parent_comparison_does_not_pick_one_of_two_declared_versions(self):
        def pchange(p):p['expected_parent_current']['identity']['revision']='other'
        def bchange(b):
            other=copy.deepcopy(b['sources']['lineage_inputs'][0]);other['identity']['revision']='other'
            b['sources']['lineage_inputs'].append(other)
        q,r,_,raws,_,raw,_,basis=spawn_bundle(proposal_change=pchange,body_change=bchange)
        self.assertEqual(read(q,r,raws,raw,None).reason,'missing-spawn-basis')
        with self.assertRaisesRegex(c.Rejection,'spawn-parent-comparison-binding'):read(q,r,raws,raw,basis)

    def test_available_valid_carrier_does_not_supply_missing_other_carrier(self):
        q,r,_,raws,_,raw,_,basis=spawn_bundle()
        self.assertEqual(read(q,r,raws,raw,None).reason,'missing-spawn-basis')
        self.assertEqual(read(q,r,raws,None,basis).reason,'missing-creation-proposal')
        self.assertEqual(read(q,r,raws,None,None).reason,'missing-spawn-basis')
        for slot in ('lineage_inputs','authorization_inputs'):
            def change(b):b['sources'][slot]={'gap':'unknown original source'}
            q,r,_,raws,_,raw,_,basis=spawn_bundle(body_change=change)
            self.assertEqual(read(q,r,raws,raw,None).reason,'missing-spawn-basis')
            self.assertEqual(read(q,r,raws,None,basis).reason,'missing-creation-proposal')

    def test_basis_full_query_context_digest_is_not_reusable(self):
        q,_,_,raws,_,raw,_,braw=spawn_bundle()
        for field in ('purpose','request_id','consumer_request_digest'):
            v=copy.deepcopy(q);v['context'][field]=c.digest(b'changed') if field.endswith('digest') else 'changed'
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'spawn-basis-request-binding'):
                read(v,reply(v),raws,raw,braw)

    def test_wrong_basis_request_is_rejected_even_without_proposal_bytes(self):
        def change(b):b['request_digest']=c.digest(b'different query')
        q,r,_,raws,_,_,_,braw=spawn_bundle(basis_change=change)
        with self.assertRaisesRegex(c.Rejection,'spawn-basis-request-binding'):read(q,r,raws,None,braw)

    def test_wrong_wo_root_parent_and_child_identities_are_rejected(self):
        for field in ('workorder','root','parent','child'):
            def change(p):
                if field=='child':p['targets']['child']['identity']['local_identity']='other-child'
                else:
                    p[field]['local_identity']='other-'+field
                    if field=='workorder':p['ancestors'][0]['target']=copy.deepcopy(p[field])
                    elif field=='root':p['ancestors'][1]['target']=copy.deepcopy(p[field])
                    else:
                        p['ancestors'][-1]['target']=copy.deepcopy(p[field])
                        p['expected_parent_current']['identity']['local_identity']=p[field]['local_identity']
            # Deeper tree lets root and direct parent be changed independently.
            q,r,_,raws,_,raw,_,braw=spawn_bundle('grandchild',proposal_change=change)
            for supplied in (None,braw):
                with self.subTest(field=field,basis=supplied is not None),self.assertRaises(c.Rejection):read(q,r,raws,raw,supplied)

    def test_proposal_actor_lineage_and_query_lineage_are_bound(self):
        for field in ('business_application','client_application','tenant','principal'):
            def change(p):
                p['lineage'][field]['local_identity']='other'
                p['actor']['lineage']=copy.deepcopy(p['lineage'])
            q,r,_,raws,_,raw,_,braw=spawn_bundle(proposal_change=change)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'proposal-lineage-actor-binding'):read(q,r,raws,raw,braw)

    def test_all_ancestor_refs_and_order_are_exactly_bound(self):
        for field in ('digest','revision','identity'):
            def change(p):
                ref=p['ancestors'][1]['grant']
                if field=='digest':ref['digest']=c.digest(b'other ancestor')
                elif field=='revision':ref['identity']['revision']='other'
                else:ref['identity']['local_identity']='other-grant'
            q,r,_,raws,_,raw,_,braw=spawn_bundle('grandchild',proposal_change=change)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'spawn-ancestor-binding'):read(q,r,raws,raw,braw)

    def test_proposal_ancestor_omission_rejects_when_query_and_read_match(self):
        def change(p):
            # Drop the middle root and declare the remaining run to be root locally.
            p['ancestors'].pop(1);p['root']=copy.deepcopy(p['ancestors'][1]['target'])
        q,r,_,raws,_,raw,_,braw=spawn_bundle('grandchild',proposal_change=change)
        with self.assertRaises(c.Rejection):read(q,r,raws,raw,braw)

    def test_duplicate_reordered_empty_or_wo_only_ancestor_chain_rejects(self):
        *_,p,_,_,_=spawn_bundle('grandchild')
        for fault in ('duplicate','reorder','empty','wo-only'):
            v=copy.deepcopy(p)
            if fault=='duplicate':v['ancestors'].append(copy.deepcopy(v['ancestors'][-1]))
            elif fault=='reorder':v['ancestors'].reverse()
            elif fault=='empty':v['ancestors']=[]
            else:v['ancestors']=v['ancestors'][:1]
            recut_proposal(v)
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_standalone_root_parent_relations_and_child_identity_reuse_reject(self):
        *_,p,_,_,_=spawn_bundle('grandchild')
        for field in ('root','parent','child'):
            v=copy.deepcopy(p)
            if field=='child':v['targets']['child']['identity']=copy.deepcopy(v['parent'])
            else:v[field]['local_identity']='wrong'
            recut_proposal(v)
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_expected_parent_kind_owner_revision_and_target_are_not_inferred(self):
        *_,p,_,basis,_=spawn_bundle()
        for where in ('proposal','basis'):
            for fault in ('kind','owner','revision','target'):
                v=copy.deepcopy(p if where=='proposal' else basis);ref=v['expected_parent_current']
                if fault=='kind':ref['type']=ref['identity']['space']='WorkOrder'
                elif fault=='owner':ref['authority']='BP03 Authorization Authority'
                elif fault=='revision':del ref['identity']['revision']
                else:ref['identity']['local_identity']='other-parent'
                if where=='proposal':recut_proposal(v)
                if where=='basis' and fault=='target':
                    q,r,_,raws,_,raw,_,_=spawn_bundle()
                    with self.assertRaisesRegex(c.Rejection,'spawn-parent-reference-target'):
                        read(q,r,raws,raw,c.encode(v,'SpawnProposalBasis'))
                else:
                    with self.subTest(where=where,fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal' if where=='proposal' else 'SpawnProposalBasis')

    def test_parent_ref_revision_digest_namespace_and_identity_are_bound(self):
        for field in ('revision','digest'):
            def change(b):
                ref=b['expected_parent_current']
                if field=='digest':ref['digest']=c.digest(b'other parent current')
                else:ref['identity'][field]='other'
            q,r,_,raws,_,raw,_,braw=spawn_bundle(basis_change=change)
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(q,r,raws,raw,braw)
        for field in ('namespace_owner','local_identity'):
            def change(b):b['expected_parent_current']['identity'][field]='other'
            q,r,_,raws,_,raw,_,braw=spawn_bundle(basis_change=change)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'spawn-parent-reference-target'):read(q,r,raws,raw,braw)

    def test_known_parent_ref_disagreement_is_not_hidden_by_grant_lineage_gap(self):
        def pchange(p):p['expected_parent_current']['identity']['revision']='different'
        def bchange(b):b['sources']['lineage_inputs']={'gap':'unknown original source'}
        q,r,_,raws,_,raw,_,braw=spawn_bundle(proposal_change=pchange,body_change=bchange)
        with self.assertRaisesRegex(c.Rejection,'spawn-parent-comparison-binding'):read(q,r,raws,raw,braw)

    def test_parent_source_membership_cannot_be_hidden_by_basis_or_proposal_gap(self):
        for gap in ('basis','proposal'):
            def pchange(p):
                if gap=='proposal':p['expected_parent_current']={'gap':'missing'}
            def bchange(b):b['sources']['lineage_inputs'][0]['digest']=c.digest(b'other original parent source')
            def basischange(b):
                if gap=='basis':b['expected_parent_current']={'gap':'missing'}
            q,r,_,raws,_,raw,_,braw=spawn_bundle(proposal_change=pchange,body_change=bchange,basis_change=basischange)
            with self.subTest(gap=gap),self.assertRaisesRegex(c.Rejection,'spawn-parent-source-membership'):read(q,r,raws,raw,braw)

    def test_known_basis_source_membership_conflicts_precede_missing_proposal(self):
        for role,slot in [('expected_parent_current','lineage_inputs'),('expected_spawn_authorization','authorization_inputs')]:
            def change(b):b['sources'][slot][0]['digest']=c.digest(b'conflicting declared original source')
            q,r,_,raws,_,_,_,braw=spawn_bundle(body_change=change)
            with self.subTest(role=role),self.assertRaises(c.Rejection):read(q,r,raws,None,braw)

    def test_parent_gap_in_each_carrier_never_fills_currentness(self):
        for where in ('proposal','basis','grant'):
            def pchange(p):
                if where=='proposal':p['expected_parent_current']={'gap':'unknown parent'}
            def bchange(b):
                if where=='grant':b['sources']['lineage_inputs']={'gap':'unknown lineage inputs'}
            def basischange(b):
                if where=='basis':b['expected_parent_current']={'gap':'unknown parent'}
            q,r,_,raws,_,raw,_,braw=spawn_bundle(proposal_change=pchange,body_change=bchange,basis_change=basischange)
            with self.subTest(where=where):self.assertEqual(read(q,r,raws,raw,braw).reason,'spawn-proposal-required-input-gap')

    def test_auth_kind_owner_revision_and_each_exact_ref_field_are_bound(self):
        for fault in ('kind','owner','revision-missing','namespace_owner','local_identity','revision','digest'):
            def change(b):
                ref=b['expected_spawn_authorization']
                if fault=='kind':ref['type']=ref['identity']['space']='CredentialGrant'
                elif fault=='owner':ref['authority']=BP01
                elif fault=='revision-missing':del ref['identity']['revision']
                elif fault=='digest':ref['digest']=c.digest(b'other authorization')
                else:ref['identity'][fault]='other'
            if fault in ('kind','owner','revision-missing'):
                with self.subTest(fault=fault),self.assertRaises(c.Rejection):spawn_bundle(basis_change=change)
            else:
                q,r,_,raws,_,raw,_,braw=spawn_bundle(basis_change=change)
                with self.subTest(fault=fault),self.assertRaisesRegex(c.Rejection,'spawn-authorization-source-membership'):read(q,r,raws,raw,braw)

    def test_auth_basis_or_grant_gap_is_not_an_authorized_result(self):
        for where in ('basis','grant'):
            def bchange(b):
                if where=='grant':b['sources']['authorization_inputs']={'gap':'unknown authorization'}
            def change(b):
                if where=='basis':b['expected_spawn_authorization']={'gap':'unknown parent OAD'}
            q,r,_,raws,_,raw,_,braw=spawn_bundle(body_change=bchange,basis_change=change)
            out=read(q,r,raws,raw,braw)
            self.assertEqual(out.reason,'spawn-proposal-required-input-gap');self.assertEqual(out.remaining_proofs,c.UNPROVEN)

    def test_other_known_mismatch_is_not_hidden_by_basis_gaps(self):
        def pchange(p):p['targets']['child']['purpose']='different purpose'
        def change(b):
            b['expected_parent_current']={'gap':'missing'};b['expected_spawn_authorization']={'gap':'missing'}
        q,r,_,raws,_,raw,_,braw=spawn_bundle(proposal_change=pchange,basis_change=change)
        with self.assertRaisesRegex(c.Rejection,'proposal-purpose-binding'):read(q,r,raws,raw,braw)

    def test_source_command_and_all_seven_child_bounds_are_exact(self):
        for field in ('source_command','purpose','operation_boundary','capability','target','purpose-bound','operation','source_cut','time','use'):
            def change(p):
                if field=='source_command':p['source_command']['digest']=c.digest(b'other source command')
                elif field in ('purpose','operation_boundary'):p['targets']['child'][field]='other'
                else:p['targets']['child']['bounds']['purpose' if field=='purpose-bound' else field]['source_encoding']='other'
            q,r,_,raws,_,raw,_,braw=spawn_bundle(proposal_change=change)
            for supplied in (None,braw):
                with self.subTest(field=field,basis=supplied is not None),self.assertRaises(c.Rejection):read(q,r,raws,raw,supplied)

    def test_source_command_proposal_and_bounds_gaps_do_not_infer_claims(self):
        for where in ('proposal','grant'):
            for field in ('source_command','bound','proposal_ref'):
                if where=='proposal' and field=='proposal_ref':continue
                def pchange(p):
                    if where=='proposal':
                        if field=='bound':p['targets']['child']['bounds']['capability']={'gap':'unknown'}
                        else:p['source_command']={'gap':'unknown'}
                def bchange(b):
                    if where=='grant':
                        if field=='bound':b['bounds']['capability']={'gap':'unknown'}
                        else:b['sources']['proposal' if field=='proposal_ref' else 'source_command']={'gap':'unknown'}
                q,r,_,raws,_,raw,_,braw=spawn_bundle(proposal_change=pchange,body_change=bchange)
                with self.subTest(where=where,field=field):self.assertEqual(read(q,r,raws,raw,braw).reason,'spawn-proposal-required-input-gap')

    def test_future_child_execution_nonancestor_grants_and_self_sources_reject(self):
        *_,p,_,_,_=spawn_bundle()
        refs=[grant('AgentRunCapabilityGrant','future-child-grant'),grant('WorkOrderCapabilityGrant','not-the-wo-grant'),
              dict(type='AgentRun',authority=BP01,identity=dict(p['targets']['child']['identity'],revision='future'),digest=c.digest(b'future')),
              dict(type=p['type'],authority=BP01,identity=dict(p['identity'],revision='future'),digest=c.digest(b'self'))]
        for ref in refs:
            v=copy.deepcopy(p);v['targets']['child']['bounds']['capability']['source']=ref;recut_proposal(v)
            with self.subTest(kind=ref['type']),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_only_existing_declared_ancestor_grants_are_supported_sources(self):
        def change(p):p['targets']['child']['bounds']['capability']['source']=copy.deepcopy(p['ancestors'][-1]['grant'])
        def bchange(b):b['bounds']['capability']['source']=copy.deepcopy(b['ancestors'][-1]['grant'])
        q,r,_,raws,_,raw,_,braw=spawn_bundle(proposal_change=change,body_change=bchange)
        self.assertEqual(read(q,r,raws,raw,braw).reason,'grant-source-authentication-currentness-unproven')

    def test_existing_wo_root_and_parent_execution_sources_are_not_generically_forbidden(self):
        def change(p):
            for i,field in enumerate(('workorder','root','parent')):
                ident=p[field];ref=dict(type=ident['space'],authority=BP01,identity=dict(ident,revision='existing'),digest=c.digest(field.encode()))
                # root and parent coincide for shallow child; use a deeper parent below.
                p['targets']['child']['bounds'][('capability','target','operation')[i]]['source']=ref
        *_,p,_,_,_=spawn_bundle('grandchild',proposal_change=change)
        self.assertEqual(c.decode(c.encode(p,'ExecutionCreationProposal'),'ExecutionCreationProposal'),p)

    def test_oad_or_credential_ref_cannot_enter_spawn_proposal_and_form_a_cycle(self):
        *_,p,_,basis,_=spawn_bundle()
        for kind in ('OperationAuthorizationDecision','CredentialGrant'):
            v=copy.deepcopy(p);v['targets']['child']['bounds']['operation']['source']=source(kind,'would-bind-proposal',AUTH)
            recut_proposal(v)
            with self.subTest(kind=kind),self.assertRaisesRegex(c.Rejection,'spawn-authorization-outside-proposal'):c.encode(v,'ExecutionCreationProposal')

    def test_source_cut_exact_union_omission_extra_duplicate_reorder_and_null_pair(self):
        *_,p,_,_,_=spawn_bundle()
        for fault in ('omit','extra','duplicate','reorder','pair'):
            v=copy.deepcopy(p)
            if fault=='omit':v['source_cuts'].pop()
            elif fault=='extra':v['source_cuts'].append(dict(source=source('fixture-extra','extra'),encoding=None,locator=None))
            elif fault=='duplicate':v['source_cuts'].append(copy.deepcopy(v['source_cuts'][0]))
            elif fault=='reorder':v['source_cuts'].reverse()
            else:v['source_cuts'][0]['locator']=None
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_negative_unknown_missing_content_and_value_guards_precede_spawn_inputs(self):
        q,r,_,raws,_,_,_,_=spawn_bundle()
        denied=unknown(q,access='denied');old=copy.deepcopy(r)
        old['observations'][-1]['status']='reported_noncurrent';old['observations'][-1]['head']['identity']['revision']='other'
        restriction=copy.deepcopy(r);restriction['restrictions']=[dict(source=q['requested']['grant'],detail='restricted')]
        gap=copy.deepcopy(r);gap['gaps']=['unknown']
        with patch.object(c.proposals,'bind',side_effect=AssertionError('must not reach spawn inputs')):
            for response in (denied,old,unknown(q),restriction,gap):read(q,response,raws,b'malformed',b'malformed')
            self.assertEqual(read(q,r,[],b'malformed',b'malformed').reason,'missing-grant-content')
            out=c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),source_contents=raws,creation_proposal=b'malformed',spawn_basis=b'malformed')
            self.assertEqual(out.reason,'missing-value-expectation')

    def test_successor_and_existing_child_stages_do_not_parse_spawn_inputs(self):
        for existing in (False,True):
            def change(b):
                b['derivation']=dict(comparison='expected_predecessor',predecessor=grant(b['type'],b['identity']['local_identity'],'older'))
                if existing:b['creation_lineage']=dict(kind='existing',creation_grant={'gap':'unknown creation'})
            q,r,_,raws,_,raw,_,braw=spawn_bundle(body_change=change)
            with patch.object(c.proposals,'check_basis',side_effect=AssertionError('must not parse unsupported')):
                self.assertEqual(read(q,r,raws,raw,braw).reason,'committed-creation-binding-unproven' if existing else 'successor-proposal-binding-unproven')

    def test_basis_and_spawn_wire_strict_bytes_canonical_bom_duplicates_nfc_and_size(self):
        q,r,_,raws,p,raw,b,braw=spawn_bundle()
        for where in ('proposal','basis'):
            good=raw if where=='proposal' else braw
            for bad in (good.decode(),{},good+b'\n',b'\xef\xbb\xbf'+good,b'x'*65537,b'{"encoding":1,"encoding":2}'):
                with self.subTest(where=where,type=type(bad)),self.assertRaises(c.Rejection):read(q,r,raws,bad if where=='proposal' else raw,bad if where=='basis' else braw)
        p['targets']['child']['purpose']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(p,'ExecutionCreationProposal')

    def test_maximum_ancestor_chain_and_single_parse_each_body_proposal_and_basis(self):
        q,r,_,raws,_,raw,_,braw=spawn_bundle('grandchild',size=17)
        original=c.decode;calls=[]
        def counted(raw,kind):calls.append(kind);return original(raw,kind)
        with patch.object(c,'decode',side_effect=counted):out=read(q,r,raws,raw,braw)
        self.assertEqual(calls.count('GrantContent'),17)
        self.assertEqual(calls.count('ExecutionCreationProposal'),1)
        self.assertEqual(calls.count('SpawnProposalBasis'),1)
        self.assertEqual(out.reason,'grant-source-authentication-currentness-unproven')
