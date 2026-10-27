"""Independent synthetic native bytes and downstream bindings; no real BP01 source."""
import copy
import unittest
from unittest.mock import patch
import grant_read as c
from fixtures import bound, recut, source
from test_grant_proposal import rebuild, recut_proposal, initial_bundle
from test_parent_read import parent_bundle, reported_unknown
from test_grant_values import expectation

BP01='BP01 Execution Authority'
FINAL='parent-source-authentication-currentness-unproven'


def native_bundle(kind='child', *, content_change=None, response_change=None, cut_change=None):
    q,r,bodies,raws,p,praw,b,braw,pq,pqr,pr,prr=parent_bundle(kind)
    child=bodies[-1];parent=copy.deepcopy(child['direct_parent'])
    predecessor=dict(type='AgentRun',authority=BP01,identity=dict(parent,revision='parent-6'),digest=c.digest(b'fixture-old-parent-native'))
    ancestors=[copy.deepcopy(x['target']) for x in child['ancestors'][1:-1]]
    v=dict(encoding='veronica-bp01-agent-run-content-jcs-v1',type='AgentRun',authority=BP01,
           identity=dict(parent,revision='current-7'),key=copy.deepcopy(pq['key']),root=copy.deepcopy(child['root']),
           direct_parent=copy.deepcopy(ancestors[-1]) if ancestors else None,ancestors=ancestors,children=[],
           phase='running',outcome=None,comparison='expected_current',predecessor=predecessor,
           causal_decision=source('fixture-execution-transition-decision','past-activation',BP01),
           current_inputs=[source('fixture-original-current-input','past-current-input')],state_generation=7,ownership_generation=3,
           completion_criteria=bound('original-immutable-criteria',{'purpose':'original-purpose','required_results':['original-result'],'child_rules':'original-rules'}),
           publication_intent=bound('original-publication-intent',{'intent':'original-durable-intent'}),source_cuts=[])
    if content_change:content_change(v)
    v['source_cuts'] = [dict(source=copy.deepcopy(x),encoding='fixture-active-source-cut',locator='fixture-active-cut')
                        for x in v['current_inputs']] if type(v['current_inputs']) is list else []
    if cut_change:cut_change(v)
    if type(v['source_cuts']) is list:
        v['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
    vraw=c.encode(v,'ParentRunContent')
    # Native bytes define only the fixture producer's candidate Ref, never expectations at assess.
    pref=c.native.content_reference(v,vraw,c)
    p['expected_parent_current']=copy.deepcopy(pref);recut_proposal(p);praw=c.encode(p,'ExecutionCreationProposal')
    child['sources']['proposal']=c.proposal_ref(praw);child['sources']['lineage_inputs']=[copy.deepcopy(pref)]
    q,r,raws=rebuild(q,bodies)
    b.update(request_digest=c.digest(c.encode(q,'GrantReadQuery')),expected_parent_current=copy.deepcopy(pref));braw=c.encode(b,'SpawnProposalBasis')
    pq.update(requested=copy.deepcopy(pref),grant_request_digest=c.digest(c.encode(q,'GrantReadQuery')),spawn_basis_digest=c.digest(braw),proposal_digest=c.digest(praw))
    pqr=c.encode(pq,'ParentReadQuery')
    pr.update({k:copy.deepcopy(pq[k]) for k in c.parent_reader.SCOPE});pr.update(request_digest=c.digest(pqr),head=copy.deepcopy(pref),reported_head_phase=v['phase'])
    if response_change:response_change(pr)
    return dict(q=q,r=r,raws=raws,bodies=bodies,p=p,praw=praw,b=b,braw=braw,pq=pq,pqr=pqr,pr=pr,prr=c.encode(pr,'ParentReadCandidate'),v=v,vraw=vraw)


def read(f, **changes):
    args=dict(source_contents=f['raws'],value_expectations=[c.encode(expectation(f['q']),'GrantValueExpectation')],
              creation_proposal=f['praw'],spawn_basis=f['braw'],parent_read_query=f['pqr'],parent_read=f['prr'],parent_content=f['vraw'])
    args.update(changes)
    return c.assess(c.encode(f['q'],'GrantReadQuery'),c.encode(f['r'],'GrantReadCandidate'),**args)


class ParentContentTests(unittest.TestCase):
    def test_root_parent_and_deep_parent_native_bytes_roundtrip_remain_unverified(self):
        for kind in ('child','grandchild'):
            f=native_bundle(kind);out=read(f)
            self.assertEqual(c.decode(f['vraw'],'ParentRunContent'),f['v'])
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved',FINAL,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            self.assertNotIn('authorized',out.__dict__);self.assertNotIn('digest',f['v']);self.assertFalse(hasattr(c,'parent_ref'))

    def test_every_native_top_level_field_required_and_closed(self):
        f=native_bundle()
        for k in [*f['v'],'current','authenticated','digest']:
            v=copy.deepcopy(f['v'])
            if k in v:del v[k]
            else:v[k]=True
            with self.subTest(field=k),self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')

    def test_noncanonical_bytes_duplicate_bom_nfc_and_size_rejected(self):
        f=native_bundle()
        for raw in (b' '+f['vraw'],b'\xef\xbb\xbf'+f['vraw'],f['vraw'].replace(b'{',b'{"type":"AgentRun",',1),b' '*65537):
            with self.subTest(raw=raw[:25]),self.assertRaises(c.Rejection):read(f,parent_content=raw)
        v=copy.deepcopy(f['v']);v['identity']['local_identity']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')

    def test_owner_kind_namespace_and_version_are_not_substituted(self):
        f=native_bundle()
        for field in ('authority','type','identity.space','identity.revision'):
            v=copy.deepcopy(f['v'])
            if field=='identity.revision':del v['identity']['revision']
            elif field=='identity.space':v['identity']['space']='WorkOrder'
            else:v[field]='wrong-owner-or-kind'
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')

    def test_phase_outcome_has_closed_only_terminal_rule(self):
        for phase in ('ready','running','waiting','suspending','suspended','stopping','closed'):
            for outcome in (None,'succeeded','failed','cancelled'):
                f=native_bundle();v=f['v'];v.update(phase=phase,outcome=outcome)
                if (phase=='closed')==(outcome is not None):c.encode(v,'ParentRunContent')
                else:
                    with self.subTest(phase=phase,outcome=outcome),self.assertRaisesRegex(c.Rejection,'phase-outcome'):c.encode(v,'ParentRunContent')
        for phase in ('unresolved','completed','active'):
            v=native_bundle()['v'];v['phase']=phase
            with self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')

    def test_running_waiting_need_owner_but_ready_after_resume_may_keep_owner(self):
        for phase in ('running','waiting'):
            v=native_bundle()['v'];v.update(phase=phase,ownership_generation=None)
            with self.assertRaisesRegex(c.Rejection,'owner-required'):c.encode(v,'ParentRunContent')
        v=native_bundle()['v'];v.update(phase='ready',ownership_generation=4);c.encode(v,'ParentRunContent')

    def test_generation_integer_safe_range_and_independence(self):
        for field in ('state_generation','ownership_generation'):
            for val in (True,2.0,-1,9007199254740992):
                v=native_bundle()['v'];v[field]=val
                with self.subTest(field=field,val=val),self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')
        v=native_bundle()['v'];v.update(state_generation=2,ownership_generation=9007199254740991);c.encode(v,'ParentRunContent')

    def test_initial_ready_generation_and_explicit_absence(self):
        v=native_bundle()['v'];v.update(comparison='expected_absence',predecessor=None,phase='ready',ownership_generation=None,state_generation=1);recut(v)
        c.encode(v,'ParentRunContent')
        for origin in (0,2,5,9007199254740991):
            w=copy.deepcopy(v);w['state_generation']=origin;c.encode(w,'ParentRunContent')
        for field,val in (('phase','running'),('ownership_generation',1),('predecessor',native_bundle()['v']['predecessor'])):
            w=copy.deepcopy(v);w[field]=val
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(w,'ParentRunContent')

    def test_predecessor_exact_kind_owner_logical_version_required(self):
        for fault in ('missing','owner','kind','logical','same-version'):
            v=native_bundle()['v']
            if fault=='missing':v['predecessor']=None
            elif fault=='owner':v['predecessor']['authority']='BP03 Authorization Authority'
            elif fault=='kind':v['predecessor']['type']=v['predecessor']['identity']['space']='WorkOrder'
            elif fault=='logical':v['predecessor']['identity']['local_identity']='other'
            elif fault=='same-version':v['predecessor']['identity']['revision']=v['identity']['revision']
            recut(v)
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')

    def test_opaque_revision_does_not_derive_generation_or_owner_history(self):
        f=native_bundle(content_change=lambda v:v['identity'].update(revision='opaque-revision-Z'))
        self.assertEqual(read(f).reason,FINAL)

    def test_root_ancestor_direct_parent_and_child_cycles_rejected(self):
        for fault in ('root','parent','ancestor-self','ancestor-duplicate','child-self','child-ancestor','child-duplicate'):
            v=native_bundle('grandchild')['v']
            if fault=='root':v['root']['local_identity']='other'
            elif fault=='parent':v['direct_parent']['local_identity']='other'
            elif fault=='ancestor-self':v['ancestors']=[{k:v['identity'][k] for k in ('space','namespace_owner','local_identity')}]
            elif fault=='ancestor-duplicate':v['ancestors']*=2
            elif fault=='child-self':v['children']=[{k:v['identity'][k] for k in ('space','namespace_owner','local_identity')}]
            elif fault=='child-ancestor':v['children']=[v['ancestors'][0]]
            else:v['children']=[copy.deepcopy(v['root']),copy.deepcopy(v['root'])]
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')

    def test_declared_current_input_order_and_conflicting_refs_reject(self):
        v=native_bundle()['v'];v['current_inputs']*=2;recut(v)
        with self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')
        v=native_bundle()['v'];x=copy.deepcopy(v['current_inputs'][0]);x['digest']=c.digest(b'fork');v['current_inputs'].append(x)
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):recut(v)

    def test_causal_decision_role_and_version_required(self):
        for fault in ('owner','version','fact'):
            v=native_bundle()['v']
            if fault=='owner':v['causal_decision']['authority']='BP03 Authorization Authority'
            elif fault=='version':del v['causal_decision']['identity']['revision']
            else:v['causal_decision']['type']=v['causal_decision']['identity']['space']='AgentRun'
            recut(v)
            with self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')

    def test_native_payload_digest_is_not_read_report_or_derivation_digest(self):
        f=native_bundle()
        for raw in (f['prr'],f['praw'],f['raws'][-1]):
            with self.assertRaises(c.Rejection):read(f,parent_content=raw)
        v=copy.deepcopy(f['v']);v['state_generation']+=1;raw=c.encode(v,'ParentRunContent')
        with self.assertRaisesRegex(c.Rejection,'parent-content-reference-binding'):read(f,parent_content=raw)

    def test_all_lineage_and_workorder_key_fields_bind_with_missing_read_pair(self):
        for field in (*native_bundle()['v']['key']['lineage'],'workorder'):
            f=native_bundle();v=f['v'];slot=v['key']['workorder'] if field=='workorder' else v['key']['lineage'][field];slot['local_identity']='other'
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'parent-content-key-binding'):
                read(f,parent_content=c.encode(v,'ParentRunContent'),parent_read_query=None,parent_read=None)

    def test_parent_target_root_and_ordered_ancestor_bind_without_read_pair(self):
        f=native_bundle('grandchild');v=f['v'];v['identity']['local_identity']='other-parent';v['predecessor']['identity']['local_identity']='other-parent';recut(v)
        with self.assertRaisesRegex(c.Rejection,'parent-content-target-binding'):read(f,parent_content=c.encode(v,'ParentRunContent'),parent_read_query=None,parent_read=None)
        f=native_bundle('grandchild');v=f['v'];v['ancestors'][0]['local_identity']='other-root';v['root']=copy.deepcopy(v['ancestors'][0]);v['direct_parent']=copy.deepcopy(v['root'])
        with self.assertRaisesRegex(c.Rejection,'parent-content-target-binding'):read(f,parent_content=c.encode(v,'ParentRunContent'),parent_read_query=None,parent_read=None)

    def test_active_cuts_are_independent_of_historical_and_causal_anchors(self):
        f=native_bundle()
        self.assertNotIn(f['v']['predecessor'],[x['source'] for x in f['v']['source_cuts']])
        self.assertEqual(read(f).reason,FINAL)
        for change in (lambda v:v.update(source_cuts=[]),
                       lambda v:v['source_cuts'].append(dict(source=source('fixture-other-active-source','independent-active'),encoding='fixture',locator='cut'))):
            f=native_bundle(cut_change=change)
            self.assertEqual(read(f).reason,FINAL)
        f=native_bundle(cut_change=lambda v:v.update(source_cuts={'gap':'active source cuts unknown'}))
        self.assertEqual(read(f).reason,'parent-content-required-input-gap')
        for fault in ('duplicate','wrong-digest','pair','owner','self','future'):
            f=native_bundle();v=f['v']
            if fault=='duplicate':v['source_cuts'].append(copy.deepcopy(v['source_cuts'][0]))
            elif fault=='wrong-digest':v['source_cuts'][0]['source']['digest']=c.digest(b'fork of a separately declared input')
            elif fault=='pair':v['source_cuts'][0]['locator']=None
            elif fault=='owner':
                x=copy.deepcopy(v['predecessor']);x['authority']='BP03 Authorization Authority';v['source_cuts']=[dict(source=x,encoding='fixture',locator='cut')]
            elif fault=='self':
                x=copy.deepcopy(v['predecessor']);x['identity']['revision']='unselected-own-history';v['source_cuts']=[dict(source=x,encoding='fixture',locator='cut')]
            else:
                x=dict(type='AgentRun',authority=BP01,identity=dict(f['bodies'][-1]['target'],revision='future'),digest=c.digest(b'future'))
                v['source_cuts']=[dict(source=x,encoding='fixture',locator='cut')]
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):read(f,parent_content=c.encode(v,'ParentRunContent'),parent_read_query=None,parent_read=None)

    def test_criteria_and_publication_opaque_bytes_have_canonical_digest(self):
        for field in ('completion_criteria','publication_intent'):
            for fault in ('noncanonical','digest','nfc'):
                v=native_bundle()['v']
                if fault=='noncanonical':v[field]['payload']='{} '
                elif fault=='digest':v[field]['payload_digest']=c.digest(b'other')
                else:v[field]['payload']='"e\u0301"'
                recut(v)
                with self.subTest(field=field,fault=fault),self.assertRaises(c.Rejection):c.encode(v,'ParentRunContent')

    def test_missing_native_does_not_synthesize_content_from_report(self):
        self.assertEqual(read(native_bundle(),parent_content=None).reason,'missing-parent-content')

    def test_required_gaps_and_null_cut_remain_unresolved(self):
        for field in ('causal_decision','current_inputs','completion_criteria','publication_intent'):
            f=native_bundle(content_change=lambda v:v.update({field:{'gap':'original source unknown'}}))
            self.assertEqual(read(f).reason,'parent-content-required-input-gap')
        f=native_bundle(cut_change=lambda v:v['source_cuts'][0].update(encoding=None,locator=None))
        self.assertEqual(read(f).reason,'parent-content-required-input-gap')

    def test_bad_native_binding_not_hidden_by_missing_other_carriers(self):
        f=native_bundle();v=copy.deepcopy(f['v']);v['state_generation']+=1;raw=c.encode(v,'ParentRunContent')
        for changes in ({'parent_read_query':None},{'parent_read':None},{'creation_proposal':None},{'spawn_basis':None},
                        {'parent_read_query':None,'parent_read':None,'creation_proposal':None,'spawn_basis':None}):
            with self.subTest(changes=changes),self.assertRaises(c.Rejection):read(f,parent_content=raw,**changes)

    def test_known_phase_contradiction_before_negative_unknown_or_missing_partner(self):
        for status in ('reported_current','reported_noncurrent'):
            f=native_bundle();pr=f['pr'];pr['reported_head_phase']='closed'
            if status=='reported_noncurrent':pr['status']=status;pr['head']['identity']['revision']='later-head'
            raw=c.encode(pr,'ParentReadCandidate')
            if status=='reported_current':
                with self.assertRaisesRegex(c.Rejection,'reported-phase-binding'):read(f,parent_read=raw,parent_read_query=None)
            else:self.assertEqual(read(f,parent_read=raw).reason,'reported-parent-noncurrent')

    def test_phase_unknown_never_filled_by_native_running(self):
        f=native_bundle(response_change=lambda v:v.update(reported_head_phase=None))
        self.assertEqual(read(f).reason,'parent-phase-unknown')

    def test_known_negative_or_unknown_preserved_without_native(self):
        for fault,reason in (('denied','reported-parent-read-denied'),('noncurrent','reported-parent-noncurrent'),('unknown','parent-current-knowledge-incomplete')):
            def change(v):
                if fault=='denied':reported_unknown(v,access='denied')
                elif fault=='unknown':reported_unknown(v)
                else:v.update(status='reported_noncurrent');v['head']['identity']['revision']='later'
            f=native_bundle(response_change=change)
            self.assertEqual(read(f,parent_content=None).reason,reason)
            self.assertEqual(read(f).reason,reason)

    def test_nonrunning_native_and_report_stays_local_block(self):
        for phase in ('ready','waiting','suspending','suspended','stopping','closed'):
            def change(v):v.update(phase=phase,outcome='failed' if phase=='closed' else None)
            self.assertEqual(read(native_bundle(content_change=change)).reason,'reported-parent-not-running')

    def test_own_other_revision_source_not_equal_predecessor_reject(self):
        v=native_bundle()['v'];x=copy.deepcopy(v['predecessor']);x['identity']['revision']='other-history';v['current_inputs']=[x];recut(v)
        with self.assertRaisesRegex(c.Rejection,'self-source'):c.encode(v,'ParentRunContent')

    def test_future_child_topology_and_source_reject_before_missing_read(self):
        f=native_bundle();v=f['v'];v['children']=[copy.deepcopy(f['bodies'][-1]['target'])]
        with self.assertRaisesRegex(c.Rejection,'future-child-topology'):read(f,parent_content=c.encode(v,'ParentRunContent'),parent_read_query=None,parent_read=None)
        childref=dict(type='AgentRun',authority=BP01,identity=dict(f['bodies'][-1]['target'],revision='future'),digest=c.digest(b'future'))
        v=f['v'];v['children']=[];v['current_inputs']=[childref];recut(v)
        with self.assertRaisesRegex(c.Rejection,'future-spawn-source'):read(f,parent_content=c.encode(v,'ParentRunContent'),parent_read_query=None,parent_read=None)

    def test_future_spawn_proposal_command_grant_or_authorization_source_reject(self):
        for field in ('proposal','source_command','grant','authorization'):
            f=native_bundle();child=f['bodies'][-1]
            x=child['sources'][field] if field in ('proposal','source_command') else f['q']['requested']['grant'] if field=='grant' else f['b']['expected_spawn_authorization']
            v=f['v'];v['current_inputs']=[copy.deepcopy(x)];recut(v)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,{'proposal':'future-spawn-source','source_command':'future-spawn-command','grant':'future-child-grant','authorization':'future-spawn-authorization'}[field]):
                read(f,parent_content=c.encode(v,'ParentRunContent'),parent_read_query=None,parent_read=None)

    def test_native_extra_on_initial_is_rejected_and_original_negative_stays_first(self):
        f=native_bundle();q,r,_,raws,_,praw=initial_bundle()
        with self.assertRaisesRegex(c.Rejection,'unexpected-parent-read-input'):
            c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),source_contents=raws,
                     value_expectations=[c.encode(expectation(q),'GrantValueExpectation')],creation_proposal=praw,parent_content=f['vraw'])
        f['r']['read_access']='denied';f['r']['cut']=None
        for x in f['r']['observations']:x.update(status='unknown',head=None)
        self.assertEqual(read(f,parent_content=b'not-json').reason,'reported-source-read-denied')

    def test_each_native_and_existing_carrier_decodes_once(self):
        f=native_bundle('grandchild')
        with patch.object(c,'decode',wraps=c.decode) as decode:
            self.assertEqual(read(f).reason,FINAL)
        kinds=[call.args[1] for call in decode.call_args_list]
        for kind in ('ExecutionCreationProposal','SpawnProposalBasis','ParentReadQuery','ParentReadCandidate','ParentRunContent'):
            self.assertEqual(kinds.count(kind),1,kind)
        self.assertEqual(kinds.count('GrantContent'),4)
