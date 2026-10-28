"""Synthetic initial request content; no authenticated proposal or creation fact."""
import copy
import unittest
from unittest.mock import patch
import grant_read as c
from fixtures import AUTH, bound, grant, identity, recut, reply, source, unknown
from test_grant_values import bundle as value_bundle, expectation

BP01 = 'BP01 Execution Authority'


def recut_proposal(p):
    p['source_cuts'] = [dict(source=copy.deepcopy(s), encoding='fixture-proposal-source-cut', locator='fixture-cut')
                        for s in c.native.declared_sources(p, c)]
    return p


def rebuild(q, bodies):
    q = copy.deepcopy(q); bindings, raws = [], []
    for body in bodies:
        body = copy.deepcopy(body); body['ancestors'] = copy.deepcopy(bindings)
        recut(body); raw = c.encode(body, 'GrantContent'); raws.append(raw)
        bindings.append(dict(target=copy.deepcopy(body['target']), grant=c.content_ref(raw)))
    q['expected_ancestors'], q['requested'] = bindings[:-1], bindings[-1]
    return q, reply(q), raws


def initial_bundle(kind='root', *, proposal_change=None, body_change=None):
    q, _, bodies, _ = value_bundle(kind)
    wo = bodies[0]; root = bodies[-1] if kind == 'root' else wo
    def proposed(body, target):
        return dict(identity=copy.deepcopy(target), purpose=body['purpose'], operation_boundary=body['operation_boundary'],
                    bounds=copy.deepcopy(body['bounds']), comparison='expected_absence')
    p = dict(encoding='veronica-bp01-creation-proposal-jcs-v1', type='ExecutionCreationProposal', authority=BP01,
             identity=dict(identity('ExecutionCreationProposal','fixture-initial-proposal',BP01), revision='1'),
             mode='workorder_root', lineage=copy.deepcopy(wo['key']['lineage']), actor=copy.deepcopy(wo['actor']),
             targets=dict(workorder=proposed(wo,wo['key']['workorder']), root=proposed(root,wo['root'])),
             source_command=source('fixture-source-create-command','create-command'),
             admission=source('WorkOrderAdmissionDecision','admission',AUTH), source_cuts=[])
    if proposal_change: proposal_change(p)
    recut_proposal(p); raw = c.encode(p, 'ExecutionCreationProposal'); pref = c.proposal_ref(raw)
    for i, b in enumerate(bodies):
        b['sources'].update(proposal=copy.deepcopy(pref), source_command=copy.deepcopy(p['source_command']), admission=copy.deepcopy(p['admission']))
        if body_change: body_change(b, i)
    q, r, raws = rebuild(q, bodies)
    return q, r, bodies, raws, p, raw


def read(q, r, raws, proposal):
    return c.assess(c.encode(q,'GrantReadQuery'), c.encode(r,'GrantReadCandidate'), source_contents=raws,
                    value_expectations=[c.encode(expectation(q),'GrantValueExpectation')], creation_proposal=proposal)


class InitialCreationProposalTests(unittest.TestCase):
    def test_wo_and_root_matching_candidates_remain_unverified(self):
        for kind in ('workorder','root'):
            q,r,_,raws,p,raw = initial_bundle(kind)
            out = read(q,r,raws,raw)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),
                             ('unresolved','grant-source-authentication-currentness-unproven','unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            self.assertEqual(c.decode(raw,'ExecutionCreationProposal'),p)
            self.assertNotIn('digest',p); self.assertNotIn('current',p)
            self.assertNotIn('authorized',out.__dict__)

    def test_no_future_instances_grants_or_second_create_oad_are_required(self):
        q,r,bodies,raws,p,raw = initial_bundle()
        self.assertNotIn('authorization',p); self.assertNotIn('creation_binding',p)
        self.assertEqual(p['targets']['workorder']['comparison'],'expected_absence')
        self.assertEqual(p['targets']['root']['comparison'],'expected_absence')
        self.assertFalse(any(s['type'] in (*c.GRANT_FOR.values(),'WorkOrder','AgentRun','OperationAuthorizationDecision')
                             for s in c.native.declared_sources(p,c)))
        self.assertEqual(read(q,r,raws,raw).reason,'grant-source-authentication-currentness-unproven')

    def test_every_top_level_and_per_target_field_is_closed_required(self):
        *_,p,raw = initial_bundle()
        for path in [(),('targets',),('targets','workorder'),('targets','root')]:
            original = p
            for k in path: original = original[k]
            for name in [*original,'extra']:
                value = copy.deepcopy(p); obj=value
                for k in path: obj=obj[k]
                if name=='extra': obj[name]='unsupported'
                else: del obj[name]
                with self.subTest(path=path,field=name),self.assertRaises(c.Rejection):
                    c.encode(value,'ExecutionCreationProposal')

    def test_header_kind_owner_namespace_request_revision_and_mode(self):
        *_,p,raw = initial_bundle()
        for fault in ('type','authority','space','namespace','revision','mode'):
            v=copy.deepcopy(p)
            if fault in ('type','authority','mode'): v[fault]='other'
            elif fault=='space': v['identity']['space']='WorkOrder'
            elif fault=='namespace': v['identity']['namespace_owner']='BP03 Authorization Authority'
            else: del v['identity']['revision']
            with self.subTest(fault=fault),self.assertRaises(c.Rejection): c.encode(v,'ExecutionCreationProposal')

    def test_both_target_kinds_and_comparisons_are_explicit(self):
        *_,p,_=initial_bundle()
        for target in ('workorder','root'):
            for fault in ('kind','revision','comparison'):
                v=copy.deepcopy(p); t=v['targets'][target]
                if fault=='kind': t['identity']['space']='AgentRun' if target=='workorder' else 'WorkOrder'
                elif fault=='revision': t['identity']['revision']='future'
                else: t['comparison']='expected_current'
                with self.subTest(target=target,fault=fault),self.assertRaises(c.Rejection): c.encode(v,'ExecutionCreationProposal')

    def test_actor_must_bind_its_declared_lineage(self):
        *_,p,_=initial_bundle();p['actor']['lineage']['tenant']['local_identity']='other'
        with self.assertRaisesRegex(c.Rejection,'proposal-actor-lineage'):c.encode(p,'ExecutionCreationProposal')

    def test_changed_content_cannot_borrow_the_old_proposal_reference(self):
        q,r,_,raws,p,_=initial_bundle();p['targets']['root']['purpose']='changed'
        raw=c.encode(p,'ExecutionCreationProposal')
        with self.assertRaisesRegex(c.Rejection,'proposal-reference-binding'):read(q,r,raws,raw)

    def test_exact_proposal_request_identity_revision_and_digest_are_bound(self):
        for field in ('local_identity','revision','digest'):
            def change(b,i):
                ref=b['sources']['proposal']
                if field=='digest':ref['digest']=c.digest(b'other')
                else:ref['identity'][field]='other'
            q,r,_,raws,_,raw=initial_bundle(body_change=change)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'proposal-reference-binding'):read(q,r,raws,raw)

    def test_root_requires_wo_and_root_to_point_at_the_same_proposal(self):
        def change(b,i):
            if i==0:b['sources']['proposal']['identity']['local_identity']='other-proposal'
        q,r,_,raws,_,raw=initial_bundle(body_change=change)
        with self.assertRaisesRegex(c.Rejection,'proposal-common-proposal-binding'):read(q,r,raws,raw)

    def test_wo_read_checks_only_its_body_and_rejects_extra_root_content(self):
        q,r,_,raws,_,raw=initial_bundle('workorder')
        self.assertEqual(len(raws),1)
        self.assertEqual(read(q,r,raws,raw).reason,'grant-source-authentication-currentness-unproven')
        _,_,_,other,_,_=initial_bundle('root')
        with self.assertRaisesRegex(c.Rejection,'content-reference-binding'):read(q,r,[*raws,other[-1]],raw)

    def test_changed_planned_wo_and_root_identities_reject_with_pinned_new_proposal(self):
        for name in ('workorder','root'):
            def change(p):p['targets'][name]['identity']['local_identity']='different-planned-id'
            q,r,_,raws,_,raw=initial_bundle(proposal_change=change)
            with self.subTest(target=name),self.assertRaisesRegex(c.Rejection,'proposal-planned-identities-binding'):read(q,r,raws,raw)

    def test_each_product_lineage_component_is_jointly_bound(self):
        for component in ('business_application','client_application','tenant','principal'):
            def change(p):
                p['lineage'][component]['local_identity']='other'
                p['actor']['lineage']=copy.deepcopy(p['lineage'])
            q,r,_,raws,_,raw=initial_bundle(proposal_change=change)
            with self.subTest(component=component),self.assertRaisesRegex(c.Rejection,'proposal-lineage-actor-binding'):read(q,r,raws,raw)

    def test_both_targets_purpose_and_operation_are_bound(self):
        for name in ('workorder','root'):
            for field in ('purpose','operation_boundary'):
                def change(p):p['targets'][name][field]='changed'
                q,r,_,raws,_,raw=initial_bundle(proposal_change=change)
                with self.subTest(target=name,field=field),self.assertRaisesRegex(c.Rejection,'proposal-'+field+'-binding'):read(q,r,raws,raw)

    def test_all_seven_bounds_are_independently_bound_for_both_targets(self):
        for name in ('workorder','root'):
            for dimension in ('capability','target','purpose','operation','source_cut','time','use'):
                def change(p):
                    b=p['targets'][name]['bounds'][dimension]
                    b['source_encoding']='changed-origin-encoding'
                q,r,_,raws,_,raw=initial_bundle(proposal_change=change)
                with self.subTest(target=name,dimension=dimension),self.assertRaisesRegex(c.Rejection,'proposal-bound-binding'):read(q,r,raws,raw)

    def test_source_command_and_admission_exact_fields_are_bound(self):
        for name in ('source_command','admission'):
            for field in ('authority','namespace_owner','local_identity','revision','digest'):
                def change(b,i):
                    ref=b['sources'][name]
                    if field in ('authority','digest'):ref[field]=c.digest(b'other') if field=='digest' else 'other-owner'
                    else:ref['identity'][field]='other'
                if name=='admission' and field=='authority':
                    with self.assertRaises(c.Rejection):initial_bundle(body_change=change)
                    continue
                q,r,_,raws,_,raw=initial_bundle(body_change=change)
                with self.subTest(name=name,field=field),self.assertRaisesRegex(c.Rejection,'proposal-'+name+'-binding'):read(q,r,raws,raw)

    def test_distinct_wo_root_bounds_purposes_and_operation_boundaries_supported(self):
        def proposal_change(p):
            p['targets']['workorder'].update(purpose='wo-purpose',operation_boundary='wo-boundary')
            p['targets']['workorder']['bounds']['use']=bound('a-use',{'maximum_uses':100})
        def body_change(b,i):
            if i==0:
                b.update(purpose='wo-purpose',operation_boundary='wo-boundary')
                b['bounds']['use']=bound('a-use',{'maximum_uses':100})
        q,r,_,raws,_,raw=initial_bundle(proposal_change=proposal_change,body_change=body_change)
        self.assertEqual(read(q,r,raws,raw).reason,'grant-source-authentication-currentness-unproven')

    def test_more_restrictive_generic_bounds_require_separate_profile(self):
        def change(p):p['targets']['root']['bounds']['use']=bound('a-use',{'maximum_uses':9})
        q,r,_,raws,_,raw=initial_bundle(proposal_change=change)
        with self.assertRaisesRegex(c.Rejection,'proposal-bound-binding'):read(q,r,raws,raw)

    def test_derivation_idempotency_and_payload_are_not_proposal_or_command_digest(self):
        def change(b,i):b.update(idempotency_identity='bp03-derivation-'+str(i),payload_digest=c.digest(b'independent BP03 derive'))
        q,r,bodies,raws,p,raw=initial_bundle(body_change=change)
        self.assertTrue(all(b['payload_digest'] not in (c.digest(raw),p['source_command']['digest']) for b in bodies))
        self.assertEqual(read(q,r,raws,raw).reason,'grant-source-authentication-currentness-unproven')

    def test_missing_proposal_bytes_are_unresolved(self):
        q,r,_,raws,_,_=initial_bundle()
        self.assertEqual(read(q,r,raws,None).reason,'missing-creation-proposal')

    def test_missing_or_gap_sources_cannot_be_inferred_from_matching_proposal(self):
        for name in ('proposal','source_command','admission'):
            def change(b,i):b['sources'][name]={'gap':'unknown original source'}
            q,r,_,raws,_,raw=initial_bundle(body_change=change)
            with self.subTest(source=name):self.assertEqual(read(q,r,raws,raw).reason,'creation-proposal-required-input-gap')

    def test_each_bound_gap_in_either_carrier_remains_unresolved(self):
        for which in ('proposal','grant'):
            for name in ('workorder','root'):
                def pchange(p):
                    if which=='proposal':p['targets'][name]['bounds']['capability']={'gap':'unknown'}
                def bchange(b,i):
                    if which=='grant' and i==(0 if name=='workorder' else 1):b['bounds']['capability']={'gap':'unknown'}
                q,r,_,raws,_,raw=initial_bundle(proposal_change=pchange,body_change=bchange)
                with self.subTest(which=which,target=name):self.assertEqual(read(q,r,raws,raw).reason,'creation-proposal-required-input-gap')

    def test_proposal_command_or_admission_gap_remains_unresolved(self):
        for name in ('source_command','admission'):
            def change(p):p[name]={'gap':'original source unknown'}
            q,r,_,raws,_,raw=initial_bundle(proposal_change=change)
            self.assertEqual(read(q,r,raws,raw).reason,'creation-proposal-required-input-gap')

    def test_known_mismatch_not_hidden_by_another_gap(self):
        def change(b,i):
            b['sources']['admission']={'gap':'unknown'}
            if i==1:b['purpose']='mismatch'
        q,r,_,raws,_,raw=initial_bundle(body_change=change)
        with self.assertRaisesRegex(c.Rejection,'proposal-purpose-binding'):read(q,r,raws,raw)

    def test_common_known_sources_conflict_is_not_hidden_by_proposal_gap(self):
        for name in ('source_command','admission'):
            def pchange(p):p[name]={'gap':'unknown common source'}
            def bchange(b,i):
                b['sources'][name]=source('fixture-source-create-command' if name=='source_command' else 'WorkOrderAdmissionDecision',
                                          'conflicting-'+str(i),AUTH if name=='admission' else 'fixture-original-owner')
            q,r,_,raws,_,raw=initial_bundle(proposal_change=pchange,body_change=bchange)
            with self.subTest(name=name),self.assertRaisesRegex(c.Rejection,'proposal-common-'+name+'-binding'):
                read(q,r,raws,raw)

    def test_all_common_refs_conflict_also_precedes_missing_proposal(self):
        for name in ('proposal','source_command','admission'):
            def change(b,i):
                if i==1:b['sources'][name]['digest']=c.digest(b'conflicting common source')
            q,r,_,raws,_,_=initial_bundle(body_change=change)
            with self.subTest(name=name),self.assertRaisesRegex(c.Rejection,'proposal-common-'+name+'-binding'):
                read(q,r,raws,None)

    def test_proposal_reference_dimensions_conflict_before_missing_bytes(self):
        for field in ('type','namespace_owner','local_identity','revision','digest'):
            def change(b,i):
                if i!=1:return
                ref=b['sources']['proposal']
                if field=='type':ref['type']=ref['identity']['space']='other-BP01-request'
                elif field=='digest':ref['digest']=c.digest(b'other-proposal')
                else:ref['identity'][field]='other'
            q,r,_,raws,_,_=initial_bundle(body_change=change)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'proposal-common-proposal-binding'):
                read(q,r,raws,None)

    def test_proposal_gaps_and_equal_refs_do_not_infer_missing_bytes(self):
        q,r,_,raws,_,raw=initial_bundle()
        self.assertEqual(read(q,r,raws,None).reason,'missing-creation-proposal')
        for missing in (0,1,'both'):
            def change(b,i):
                if missing=='both' or i==missing:b['sources']['proposal']={'gap':'unknown exact proposal'}
            q,r,_,raws,_,raw=initial_bundle(body_change=change)
            with self.subTest(missing=missing):
                self.assertEqual(read(q,r,raws,None).reason,'missing-creation-proposal')
                self.assertEqual(read(q,r,raws,raw).reason,'creation-proposal-required-input-gap')

    def test_common_equal_sources_and_actual_missing_inputs_stay_unresolved(self):
        for name in ('source_command','admission'):
            def pchange(p):p[name]={'gap':'unknown common source'}
            def bchange(b,i):
                b['sources'][name]=source('fixture-source-create-command' if name=='source_command' else 'WorkOrderAdmissionDecision',
                                          'same-known-source',AUTH if name=='admission' else 'fixture-original-owner')
            q,r,_,raws,_,raw=initial_bundle(proposal_change=pchange,body_change=bchange)
            self.assertEqual(read(q,r,raws,raw).reason,'creation-proposal-required-input-gap')
            for missing in (0,1,'both'):
                def gaps(b,i):
                    if missing=='both' or i==missing:b['sources'][name]={'gap':'missing Grant source'}
                q,r,_,raws,_,raw=initial_bundle(body_change=gaps)
                with self.subTest(name=name,missing=missing):
                    self.assertEqual(read(q,r,raws,raw).reason,'creation-proposal-required-input-gap')

    def test_proposal_admission_kind_owner_and_revision_are_checked(self):
        *_,p,_=initial_bundle()
        for fault in ('kind','owner','revision'):
            v=copy.deepcopy(p);s=v['admission']
            if fault=='kind':s['type']=s['identity']['space']='OperationAuthorizationDecision'
            elif fault=='owner':s['authority']='BP01 Execution Authority'
            else:del s['identity']['revision']
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_command_is_request_not_execution_or_authorization(self):
        *_,p,_=initial_bundle()
        for kind in ('WorkOrder','AgentRun','ExecutionGrantSnapshot','ExecutionGrantStatusSnapshot','WorkOrderAdmissionDecision','OperationAuthorizationDecision','CredentialGrant'):
            v=copy.deepcopy(p);v['source_command']=source(kind,'wrong',AUTH if kind in ('ExecutionGrantSnapshot','ExecutionGrantStatusSnapshot','WorkOrderAdmissionDecision','OperationAuthorizationDecision') else 'fixture-original-owner')
            recut_proposal(v)
            with self.subTest(kind=kind),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_all_declared_source_positions_reject_future_execution_and_grant(self):
        *_,p,_=initial_bundle()
        for position in ('workorder','root'):
            for kind in ('WorkOrder','AgentRun','WorkOrderCapabilityGrant','AgentRunCapabilityGrant'):
                v=copy.deepcopy(p)
                if kind in c.GRANT_FOR.values():ref=grant(kind,'future-grant')
                else:
                    target=v['targets']['workorder' if kind=='WorkOrder' else 'root']['identity']
                    ref=dict(type=kind,authority=BP01,identity=dict(copy.deepcopy(target),revision='future'),digest=c.digest(b'future'))
                v['targets'][position]['bounds']['capability']['source']=ref
                recut_proposal(v)
                with self.subTest(position=position,kind=kind),self.assertRaisesRegex(c.Rejection,'proposal-future-(grant|execution)-source'):
                    c.encode(v,'ExecutionCreationProposal')

    def test_self_source_at_other_revision_is_still_circular(self):
        *_,p,_=initial_bundle();ref=dict(type=p['type'],authority=BP01,identity=dict(p['identity'],revision='future'),digest=c.digest(b'future'))
        p['targets']['root']['bounds']['time']['source']=ref;recut_proposal(p)
        with self.assertRaisesRegex(c.Rejection,'proposal-self-source'):c.encode(p,'ExecutionCreationProposal')

    def test_declared_cut_omission_extra_duplicate_reorder_and_pair(self):
        *_,p,_=initial_bundle()
        for fault in ('missing','extra','duplicate','reorder','pair'):
            v=copy.deepcopy(p)
            if fault=='missing':v['source_cuts'].pop()
            elif fault=='extra':v['source_cuts'].append(dict(source=source('fixture-extra','extra'),encoding=None,locator=None))
            elif fault=='duplicate':v['source_cuts'].append(copy.deepcopy(v['source_cuts'][0]))
            elif fault=='reorder':v['source_cuts'].reverse()
            else:v['source_cuts'][0]['locator']=None
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_null_cut_pair_is_missing_knowledge_not_verified_cut(self):
        q,r,bodies,_,p,_=initial_bundle()
        for cut in p['source_cuts']:cut.update(encoding=None,locator=None)
        raw=c.encode(p,'ExecutionCreationProposal')
        for b in bodies:b['sources']['proposal']=c.proposal_ref(raw)
        q,r,raws=rebuild(q,bodies)
        self.assertEqual(read(q,r,raws,raw).reason,'grant-source-authentication-currentness-unproven')
        self.assertIn('authenticate actual immutable Grant content and the original declared source bindings',read(q,r,raws,raw).remaining_proofs)

    def test_bound_payload_canonical_digest_and_nfc_are_checked(self):
        *_,p,_=initial_bundle()
        for fault in ('canonical','digest','unicode'):
            v=copy.deepcopy(p);b=v['targets']['root']['bounds']['capability']
            if fault=='canonical':b['payload']+='\n';b['payload_digest']=c.digest(b['payload'].encode())
            elif fault=='digest':b['payload_digest']=c.digest(b'wrong')
            else:v['targets']['root']['purpose']='e\u0301'
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ExecutionCreationProposal')

    def test_missing_spawn_inputs_and_unsupported_stages_do_not_parse_absent_proposal(self):
        for kind in ('child','grandchild','root','workorder'):
            q,r,bodies,raws=value_bundle(kind)
            expected='missing-spawn-basis'
            if kind in ('root','workorder'):
                b=bodies[-1];b['derivation']=dict(comparison='expected_predecessor',predecessor=grant(b['type'],b['identity']['local_identity'],'older'))
                expected='successor-proposal-binding-unproven'
                q,r,raws=rebuild(q,bodies)
            with self.subTest(kind=kind),patch.object(c.proposals,'check',side_effect=AssertionError('must not parse unsupported')):
                self.assertEqual(read(q,r,raws,None if kind in ('child','grandchild') else b'malformed').reason,expected)
        q,r,bodies,raws=value_bundle('root');b=bodies[-1]
        b['derivation']=dict(comparison='expected_predecessor',predecessor=grant(b['type'],b['identity']['local_identity'],'older'))
        b['creation_lineage']=dict(kind='existing',creation_grant={'gap':'unknown creation-bound grant'})
        q,r,raws=rebuild(q,bodies)
        self.assertEqual(read(q,r,raws,b'malformed').reason,'committed-creation-binding-unproven')

    def test_existing_negative_unknown_missing_content_and_values_precede_proposal(self):
        q,r,_,raws,_,_=initial_bundle()
        denied=unknown(q,access='denied');old=copy.deepcopy(r)
        old['observations'][-1]['status']='reported_noncurrent';old['observations'][-1]['head']['identity']['revision']='other'
        restricted=copy.deepcopy(r);restricted['restrictions']=[dict(source=q['requested']['grant'],detail='restricted')]
        gap=copy.deepcopy(r);gap['gaps']=['unknown']
        with patch.object(c.proposals,'bind',side_effect=AssertionError('must not reach proposal')):
            for response in (denied,old,unknown(q),restricted,gap):read(q,response,raws,b'malformed')
            self.assertEqual(read(q,r,[],b'malformed').reason,'missing-grant-content')
            out=c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),source_contents=raws,creation_proposal=b'malformed')
            self.assertEqual(out.reason,'missing-value-expectation')

    def test_wire_bytes_only_duplicate_keys_canonical_bom_and_size(self):
        q,r,_,raws,_,raw=initial_bundle()
        for bad in (raw.decode(),{},raw+b'\n',b'\xef\xbb\xbf'+raw,b'x'*65537,b'{"type":1,"type":2}'):
            with self.subTest(type=type(bad)),self.assertRaises(c.Rejection):read(q,r,raws,bad)
