"""Synthetic BP03 exact-OAD read applicability, never native authorization content."""
import copy
from functools import lru_cache
import unittest
from unittest.mock import patch
import grant_read as c
from fixtures import source,reply
from test_parent_content import native_bundle
from test_parent_read import reported_unknown
from test_grant_proposal import initial_bundle,rebuild,recut_proposal
from test_grant_values import expectation

FINAL='spawn-authorization-native-content-authentication-currentness-unproven'
QUERY='SpawnAuthorizationReadQuery'
RESPONSE='SpawnAuthorizationReadCandidate'


def refresh_cut(value):
    if value['cut'] is not None:
        value['cut'].update(requested=copy.deepcopy(value['requested']),scope_digest=c.spawn_authorization_reader.scope_digest(value,c))


@lru_cache(maxsize=2)
def _native_fixture(kind):
    # Test-only immutable fixture seed. Every caller gets a deep copy before mutation;
    # production reads, responses and authority are never cached.
    return native_bundle(kind)


def authorization_bundle(kind='child', *, query_change=None, response_change=None):
    f=copy.deepcopy(_native_fixture(kind));child=f['bodies'][-1]
    aq=dict(encoding='veronica-bp03-spawn-authorization-read-query-jcs-v1',operation='spawn',
            requested=copy.deepcopy(f['b']['expected_spawn_authorization']),actor=copy.deepcopy(child['actor']),
            workorder=copy.deepcopy(child['key']['workorder']),root=copy.deepcopy(child['root']),parent=copy.deepcopy(child['direct_parent']),
            parent_current=copy.deepcopy(f['b']['expected_parent_current']),parent_grants=copy.deepcopy(child['ancestors']),
            child=copy.deepcopy(child['target']),child_request_digest=c.digest(c.common.canonical_json(f['p']['targets']['child'])),
            proposal=c.proposal_ref(f['praw']),context=copy.deepcopy(f['q']['context']),
            grant_request_digest=c.digest(c.encode(f['q'],'GrantReadQuery')),spawn_basis_digest=c.digest(f['braw']))
    if query_change:query_change(aq)
    aqr=c.encode(aq,QUERY)
    ar={**copy.deepcopy({k:aq[k] for k in c.spawn_authorization_reader.SCOPE}),
        'encoding':'veronica-bp03-spawn-authorization-read-candidate-jcs-v1','issuer':'BP03 Authorization Authority',
        'request_digest':c.digest(aqr),'read_access':'reported_allowed','currentness':'reported_current','gaps':[],
        'cut':dict(encoding='veronica-bp03-spawn-authorization-source-cut-v1',authority='BP03 Authorization Authority',
                   requested=copy.deepcopy(aq['requested']),scope_digest=c.spawn_authorization_reader.scope_digest(aq,c),token='fixture-oad-original-read-cut')}
    if response_change:response_change(ar)
    refresh_cut(ar)
    f.update(aq=aq,aqr=aqr,ar=ar,arr=c.encode(ar,RESPONSE));return f


def read(f,**changes):
    args=dict(source_contents=f['raws'],value_expectations=[c.encode(expectation(f['q']),'GrantValueExpectation')],
              creation_proposal=f['praw'],spawn_basis=f['braw'],parent_read_query=f['pqr'],parent_read=f['prr'],parent_content=f['vraw'],
              spawn_authorization_read_query=f['aqr'],spawn_authorization_read=f['arr'])
    args.update(changes)
    return c.assess(c.encode(f['q'],'GrantReadQuery'),c.encode(f['r'],'GrantReadCandidate'),**args)


def change_scope(value,field):
    if field in ('actor','business_application','client_application','tenant','principal'):
        name='tenant' if field=='actor' else field
        value['actor']['lineage'][name]['local_identity']='other';value['context']['reader']['lineage']=copy.deepcopy(value['actor']['lineage'])
    elif field in ('workorder','root','parent'):
        value[field]['local_identity']='other-'+field
        index=0 if field=='workorder' else 1 if field=='root' else -1
        value['parent_grants'][index]['target']=copy.deepcopy(value[field])
        if field=='parent':value['parent_current']['identity']['local_identity']=value[field]['local_identity']
    elif field=='child':value['child']['local_identity']='other-child'
    elif field=='parent_current':value['parent_current']['identity']['revision']='another-parent-version'
    elif field=='parent_grants':value['parent_grants'][0]['grant']['digest']=c.digest(b'other ancestor grant')
    elif field in ('context-purpose','context-request','context-consumer'):
        name={'context-purpose':'purpose','context-request':'request_id','context-consumer':'consumer_request_digest'}[field]
        value['context'][name]=c.digest(b'other consumer') if field=='context-consumer' else 'other-read'
    elif field in ('requested','proposal'):value[field]['digest']=c.digest(b'other exact ref')
    else:value[field]=c.digest(b'other exact bytes')
    if 'cut' in value:refresh_cut(value)


def rebind_outer(f):
    f['q'],f['r'],f['raws']=rebuild(f['q'],f['bodies'])
    f['b']['request_digest']=c.digest(c.encode(f['q'],'GrantReadQuery'));f['braw']=c.encode(f['b'],'SpawnProposalBasis')
    f['pq']['proposal_digest']=c.digest(f['praw'])
    f['pq'].update(grant_request_digest=c.digest(c.encode(f['q'],'GrantReadQuery')),spawn_basis_digest=c.digest(f['braw']))
    f['pqr']=c.encode(f['pq'],'ParentReadQuery')
    f['pr'].update({k:copy.deepcopy(f['pq'][k]) for k in c.parent_reader.SCOPE});f['pr']['request_digest']=c.digest(f['pqr']);f['prr']=c.encode(f['pr'],'ParentReadCandidate')
    f['aq'].update(grant_request_digest=c.digest(c.encode(f['q'],'GrantReadQuery')),spawn_basis_digest=c.digest(f['braw']))
    f['aqr']=c.encode(f['aq'],QUERY)
    f['ar'].update({k:copy.deepcopy(f['aq'][k]) for k in c.spawn_authorization_reader.SCOPE});f['ar']['request_digest']=c.digest(f['aqr']);refresh_cut(f['ar']);f['arr']=c.encode(f['ar'],RESPONSE)


class SpawnAuthorizationReadTests(unittest.TestCase):
    def test_matching_parent_scoped_reads_never_supply_native_oad_or_authority(self):
        for kind in ('child','grandchild'):
            f=authorization_bundle(kind);out=read(f)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved',FINAL,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            self.assertEqual(c.decode(f['aqr'],QUERY),f['aq']);self.assertEqual(c.decode(f['arr'],RESPONSE),f['ar'])
            for field in ('authorized','usable','authenticated'):self.assertNotIn(field,out.__dict__)
            self.assertFalse(hasattr(c,'authorization_ref'))

    def test_all_fields_required_closed_and_outcome_head_key_are_not_reports(self):
        f=authorization_bundle()
        for kind,original in ((QUERY,f['aq']),(RESPONSE,f['ar'])):
            for field in [*original,'outcome','reported_outcome','head','current_head','key','authorized','authenticated']:
                v=copy.deepcopy(original)
                if field in v:del v[field]
                else:v[field]='authorized'
                with self.subTest(kind=kind,field=field),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_query_and_read_missing_remain_explicit(self):
        f=authorization_bundle()
        self.assertEqual(read(f,spawn_authorization_read_query=None,spawn_authorization_read=None).reason,'missing-spawn-authorization-read-query')
        self.assertEqual(read(f,spawn_authorization_read_query=None).reason,'missing-spawn-authorization-read-query')
        self.assertEqual(read(f,spawn_authorization_read=None).reason,'missing-spawn-authorization-current-read')

    def test_requested_oad_kind_original_owner_version_and_identity_kind(self):
        for kind in (QUERY,RESPONSE):
            for fault in ('kind','owner','version','identity-kind'):
                f=authorization_bundle();v=copy.deepcopy(f['aq' if kind==QUERY else 'ar']);ref=v['requested']
                if fault=='kind':ref['type']=ref['identity']['space']='AgentRun'
                elif fault=='owner':ref['authority']='BP01 Execution Authority'
                elif fault=='version':del ref['identity']['revision']
                else:ref['identity']['space']='WorkOrder'
                if kind==RESPONSE:refresh_cut(v)
                with self.subTest(kind=kind,fault=fault),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_all_supplied_scope_fields_bind_even_without_other_read_carrier(self):
        fields=('business_application','client_application','tenant','principal','workorder','root','parent','child','parent_current',
                'parent_grants','context-purpose','context-request','context-consumer','requested','proposal','child_request_digest',
                'grant_request_digest','spawn_basis_digest')
        f=authorization_bundle('grandchild')
        for kind in (QUERY,RESPONSE):
            for field in fields:
                v=copy.deepcopy(f['aq' if kind==QUERY else 'ar']);change_scope(v,field)
                args=dict(spawn_authorization_read_query=c.encode(v,kind) if kind==QUERY else None,
                          spawn_authorization_read=c.encode(v,kind) if kind==RESPONSE else None)
                with self.subTest(kind=kind,field=field),self.assertRaises(c.Rejection):read(f,**args)

    def test_scope_wrong_known_refs_reject_with_missing_proposal_basis_or_parent_inputs(self):
        f=authorization_bundle();v=copy.deepcopy(f['aq']);v['requested']['digest']=c.digest(b'wrong OAD')
        raw=c.encode(v,QUERY)
        for changes in ({'creation_proposal':None},{'spawn_basis':None},{'parent_read_query':None,'parent_read':None,'parent_content':None},
                        {'creation_proposal':None,'spawn_basis':None,'parent_read_query':None,'parent_read':None,'parent_content':None}):
            with self.subTest(changes=changes),self.assertRaises(c.Rejection):read(f,spawn_authorization_read_query=raw,spawn_authorization_read=None,**changes)

    def test_original_parent_carriers_cross_check_new_selection_when_other_sources_unknown(self):
        for selected in ('query','read','native'):
            f=authorization_bundle();f['bodies'][-1]['sources']['lineage_inputs']={'gap':'original lineage source unknown'}
            f['aq']['parent_current']['identity']['revision']='conflicting-parent-version';rebind_outer(f)
            args=dict(creation_proposal=None,spawn_basis=None,parent_read_query=f['pqr'] if selected=='query' else None,
                      parent_read=f['prr'] if selected=='read' else None,parent_content=f['vraw'] if selected=='native' else None)
            with self.subTest(selected=selected),self.assertRaisesRegex(c.Rejection,'spawn-authorization-reference-binding'):read(f,**args)

    def test_reader_full_lineage_must_equal_actor_lineage(self):
        f=authorization_bundle()
        for kind in (QUERY,RESPONSE):
            v=copy.deepcopy(f['aq' if kind==QUERY else 'ar']);v['context']['reader']['lineage']['tenant']['local_identity']='another'
            with self.assertRaisesRegex(c.Rejection,'reader-lineage'):c.encode(v,kind)

    def test_proposal_kind_owner_and_version_are_bp01_not_an_oad_or_execution_fact(self):
        f=authorization_bundle()
        for fault in ('kind','owner','version'):
            v=copy.deepcopy(f['aq']);ref=v['proposal']
            if fault=='kind':ref['type']=ref['identity']['space']='AgentRun'
            elif fault=='owner':ref['authority']='BP03 Authorization Authority'
            else:del ref['identity']['revision']
            with self.assertRaises(c.Rejection):c.encode(v,QUERY)

    def test_parent_grant_chain_does_not_contain_future_child_grant_or_target(self):
        f=authorization_bundle()
        for fault in ('child','kind','duplicate','wo-only','root'):
            v=copy.deepcopy(f['aq'])
            if fault=='child':v['child']=copy.deepcopy(v['parent'])
            elif fault=='kind':v['parent_grants'][0]['grant']['type']=v['parent_grants'][0]['grant']['identity']['space']='AgentRunCapabilityGrant'
            elif fault=='duplicate':v['parent_grants'].append(copy.deepcopy(v['parent_grants'][-1]))
            elif fault=='wo-only':v['parent_grants']=v['parent_grants'][:1]
            else:v['root']['local_identity']='other-root'
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,QUERY)
        v=copy.deepcopy(f['aq']);v['parent_grants'][-1]['grant']=copy.deepcopy(f['q']['requested']['grant'])
        with self.assertRaisesRegex(c.Rejection,'chain-binding'):
            read(f,spawn_authorization_read_query=c.encode(v,QUERY),spawn_authorization_read=None)
        self.assertNotIn(f['q']['requested'],f['aq']['parent_grants'])
        self.assertNotIn('child_grant',f['aq'])

    def test_operation_is_spawn_and_child_is_planned_identity_not_future_version(self):
        f=authorization_bundle()
        for fault in ('operation','child-version','child-kind'):
            v=copy.deepcopy(f['aq'])
            if fault=='operation':v['operation']='dispatch'
            elif fault=='child-version':v['child']['revision']='future-child'
            else:v['child']['space']='WorkOrder'
            with self.assertRaises(c.Rejection):c.encode(v,QUERY)

    def test_cut_owner_encoding_requested_and_scope_are_bound(self):
        f=authorization_bundle()
        for fault in ('owner','encoding','requested','scope','extra'):
            v=copy.deepcopy(f['ar']);cut=v['cut']
            if fault=='owner':cut['authority']='BP01 Execution Authority'
            elif fault=='encoding':cut['encoding']='veronica-bp03-grant-current-cut-v1'
            elif fault=='requested':cut['requested']['digest']=c.digest(b'other OAD')
            elif fault=='scope':cut['scope_digest']=c.digest(b'other read scope')
            else:cut['key']=copy.deepcopy(f['q']['key'])
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,RESPONSE)

    def test_cut_token_is_opaque_and_never_a_fence_or_use_admission(self):
        f=authorization_bundle();v=f['ar'];v['cut']['token']='different-local-read-token'
        self.assertEqual(read(f,spawn_authorization_read=c.encode(v,RESPONSE)).reason,FINAL)
        self.assertEqual(set(v['cut']),{'encoding','authority','requested','scope_digest','token'})

    def test_request_digest_and_whole_scope_pair_bind_independently(self):
        f=authorization_bundle()
        v=copy.deepcopy(f['ar']);v['request_digest']=c.digest(b'different source query')
        with self.assertRaisesRegex(c.Rejection,'read-request-binding'):read(f,spawn_authorization_read=c.encode(v,RESPONSE))
        # Without supplied basis, both basis Digest claims remain independently unknown,
        # but they cannot contradict one another in a supplied source pair.
        v=copy.deepcopy(f['ar']);v['spawn_basis_digest']=c.digest(b'other basis bytes');refresh_cut(v)
        with self.assertRaisesRegex(c.Rejection,'read-scope-binding'):read(f,spawn_basis=None,spawn_authorization_read=c.encode(v,RESPONSE))

    def test_known_currentness_requires_readable_source_cut(self):
        f=authorization_bundle()
        for status in ('reported_current','reported_noncurrent'):
            for fault in ('no-cut','denied','unknown-access'):
                v=copy.deepcopy(f['ar']);v['currentness']=status
                if fault=='no-cut':v['cut']=None
                else:v['read_access']='denied' if fault=='denied' else 'unknown'
                with self.subTest(status=status,fault=fault),self.assertRaises(c.Rejection):c.encode(v,RESPONSE)

    def test_denied_unknown_access_never_carry_read_cut(self):
        f=authorization_bundle()
        for access in ('denied','unknown'):
            v=copy.deepcopy(f['ar']);v.update(read_access=access,currentness='unknown')
            with self.assertRaisesRegex(c.Rejection,'cut-without-access'):c.encode(v,RESPONSE)

    def test_reported_negative_blocks_only_local_candidate_after_exact_full_scope(self):
        for fault,reason in (('denied','reported-spawn-authorization-read-denied'),('noncurrent','reported-spawn-authorization-noncurrent')):
            def change(v):
                if fault=='denied':v.update(read_access='denied',currentness='unknown',cut=None)
                else:v['currentness']='reported_noncurrent'
            f=authorization_bundle(response_change=change);out=read(f)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('blocked',reason,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            self.assertEqual(read(f,parent_read_query=None,parent_read=None,parent_content=None).reason,reason)

    def test_negative_without_both_source_carriers_does_not_apply(self):
        f=authorization_bundle(response_change=lambda v:v.update(read_access='denied',currentness='unknown',cut=None))
        self.assertEqual(read(f,spawn_authorization_read_query=None).reason,'missing-spawn-authorization-read-query')
        self.assertEqual(read(f,spawn_authorization_read=None).reason,'missing-spawn-authorization-current-read')

    def test_negative_with_missing_proposal_basis_keeps_original_missing_reason(self):
        f=authorization_bundle(response_change=lambda v:v.update(read_access='denied',currentness='unknown',cut=None))
        for field,reason in (('creation_proposal','missing-creation-proposal'),('spawn_basis','missing-spawn-basis')):
            out=read(f,**{field:None});self.assertEqual((out.wire_outcome,out.reason),('unresolved',reason))

    def test_negative_on_wrong_scope_rejects_before_becoming_a_block(self):
        f=authorization_bundle();v=copy.deepcopy(f['ar']);v.update(read_access='denied',currentness='unknown',cut=None)
        v['child_request_digest']=c.digest(b'another proposed operation')
        with self.assertRaisesRegex(c.Rejection,'child-request-binding'):read(f,spawn_authorization_read=c.encode(v,RESPONSE))

    def test_unknown_unavailable_damaged_conflicting_never_produce_a_winner(self):
        for status in ('unknown','unavailable','damaged','conflicting'):
            f=authorization_bundle(response_change=lambda v:v.update(currentness=status))
            out=read(f);self.assertEqual((out.wire_outcome,out.reason),('unresolved','spawn-authorization-current-knowledge-incomplete'))
            self.assertNotIn('head',f['ar']);self.assertNotIn('outcome',f['ar'])
        f=authorization_bundle();f['ar']['currentness']='multiply_current'
        with self.assertRaises(c.Rejection):c.encode(f['ar'],RESPONSE)

    def test_unknown_access_and_missing_cut_are_not_filled(self):
        f=authorization_bundle(response_change=lambda v:v.update(read_access='unknown',currentness='unknown',cut=None))
        self.assertEqual(read(f).reason,'spawn-authorization-read-access-unknown')
        f=authorization_bundle(response_change=lambda v:v.update(currentness='unknown',cut=None))
        self.assertEqual(read(f).reason,'spawn-authorization-current-knowledge-incomplete')

    def test_explicit_gaps_do_not_become_permissions_and_have_canonical_order(self):
        f=authorization_bundle(response_change=lambda v:v.update(gaps=['original source knowledge missing']))
        self.assertEqual(read(f).reason,'spawn-authorization-read-source-gap')
        for gaps in (['z','a'],['a','a']):
            f=authorization_bundle();f['ar']['gaps']=gaps
            with self.assertRaises(c.Rejection):c.encode(f['ar'],RESPONSE)

    def test_gap_in_source_slot_is_not_filled_by_report_and_known_other_scope_still_rejects(self):
        for slot in ('authorization_inputs','lineage_inputs','proposal'):
            f=authorization_bundle();f['bodies'][-1]['sources'][slot]={'gap':'unknown original source'};rebind_outer(f)
            out=read(f);self.assertEqual(out.wire_outcome,'unresolved')
            self.assertIn(out.reason,('spawn-proposal-required-input-gap','parent-read-source-gap','spawn-authorization-read-source-gap'))
            v=copy.deepcopy(f['aq']);v['child_request_digest']=c.digest(b'wrong known payload')
            with self.assertRaisesRegex(c.Rejection,'child-request-binding'):read(f,spawn_authorization_read_query=c.encode(v,QUERY))

    def test_original_parent_unknown_or_missing_stays_unresolved_despite_positive_oad_read(self):
        f=authorization_bundle()
        for changes,reason in (({'parent_read_query':None},'missing-parent-read-query'),({'parent_read':None},'missing-parent-current-read'),
                               ({'parent_content':None},'missing-parent-content')):
            self.assertEqual(read(f,**changes).reason,reason)
        v=copy.deepcopy(f['pr']);reported_unknown(v)
        self.assertEqual(read(f,parent_read=c.encode(v,'ParentReadCandidate')).reason,'parent-current-knowledge-incomplete')

    def test_oad_wrong_scope_not_hidden_by_parent_denial_unknown_or_missing(self):
        f=authorization_bundle();v=copy.deepcopy(f['aq']);v['child_request_digest']=c.digest(b'other child payload');raw=c.encode(v,QUERY)
        for state in ('denied','unknown','missing'):
            parent=copy.deepcopy(f['pr']);reported_unknown(parent,access='denied' if state=='denied' else 'reported_allowed')
            with self.subTest(state=state),self.assertRaisesRegex(c.Rejection,'child-request-binding'):
                read(f,spawn_authorization_read_query=raw,spawn_authorization_read=None,parent_read=None if state=='missing' else c.encode(parent,'ParentReadCandidate'))

    def test_original_parent_negative_precedence_remains(self):
        f=authorization_bundle(response_change=lambda v:v.update(currentness='reported_noncurrent'))
        v=copy.deepcopy(f['pr']);reported_unknown(v,access='denied')
        self.assertEqual(read(f,parent_read=c.encode(v,'ParentReadCandidate')).reason,'reported-parent-read-denied')

    def test_initial_and_unsupported_stages_reject_extra_oad_read_inputs(self):
        f=authorization_bundle();q,r,_,raws,_,praw=initial_bundle()
        for field in ('spawn_authorization_read_query','spawn_authorization_read'):
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'unexpected-spawn-authorization-read-input'):
                c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),source_contents=raws,
                         value_expectations=[c.encode(expectation(q),'GrantValueExpectation')],creation_proposal=praw,
                         **{field:f['aqr'] if field.endswith('query') else f['arr']})

    def test_original_grant_read_and_value_guards_remain_before_oad_parsing(self):
        f=authorization_bundle();f['r']['read_access']='denied';f['r']['cut']=None
        for x in f['r']['observations']:x.update(status='unknown',head=None)
        self.assertEqual(read(f,spawn_authorization_read_query=b'not-json').reason,'reported-source-read-denied')
        f=authorization_bundle()
        self.assertEqual(read(f,value_expectations=[],spawn_authorization_read_query=b'not-json').reason,'missing-value-expectation')

    def test_canonical_wire_bytes_unicode_alias_depth_and_size_guards(self):
        f=authorization_bundle()
        for raw in (b' '+f['aqr'],b'\xef\xbb\xbf'+f['aqr'],f['aqr'].replace(b'{',b'{"operation":"spawn",',1),b' '*65537):
            with self.assertRaises(c.Rejection):read(f,spawn_authorization_read_query=raw)
        v=copy.deepcopy(f['aq']);v['context']['purpose']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(v,QUERY)
        v=copy.deepcopy(f['aq']);v['requested']['identity']['revision']='latest'
        with self.assertRaises(c.Rejection):c.encode(v,QUERY)

    def test_original_oad_ref_is_never_derived_from_this_report_or_query(self):
        f=authorization_bundle()
        self.assertNotEqual(f['aq']['requested']['digest'],c.digest(f['aqr']));self.assertNotEqual(f['aq']['requested']['digest'],c.digest(f['arr']))
        self.assertNotIn('native_content',f['ar']);self.assertNotIn('digest',f['ar'])

    def test_positive_oad_report_cannot_hide_parent_native_known_conflict(self):
        f=authorization_bundle();v=copy.deepcopy(f['v']);v['state_generation']+=1
        with self.assertRaisesRegex(c.Rejection,'spawn-authorization-reference-binding'):read(f,parent_content=c.encode(v,'ParentRunContent'))

    def test_proposal_and_body_bound_gaps_keep_actual_proposal_target_bytes(self):
        for side in ('proposal','body'):
            f=authorization_bundle()
            if side=='proposal':
                f['p']['targets']['child']['bounds']['capability']={'gap':'proposed capability source unknown'}
                recut_proposal(f['p']);f['praw']=c.encode(f['p'],'ExecutionCreationProposal')
                f['bodies'][-1]['sources']['proposal']=c.proposal_ref(f['praw'])
                f['aq']['proposal']=c.proposal_ref(f['praw'])
            else:f['bodies'][-1]['bounds']['capability']={'gap':'derived capability source unknown'}
            f['aq']['child_request_digest']=c.digest(c.common.canonical_json(f['p']['targets']['child']))
            rebind_outer(f)
            with self.subTest(side=side):
                out=read(f);self.assertEqual((out.wire_outcome,out.reason),('unresolved','spawn-proposal-required-input-gap'))
                self.assertNotEqual(f['bodies'][-1]['bounds'],f['p']['targets']['child']['bounds'])
                self.assertEqual(out.assurance,'unverified_source_candidate')

    def test_missing_proposal_target_bytes_stay_unknown_while_pair_digest_still_binds(self):
        f=authorization_bundle();f['aq']['child_request_digest']=c.digest(b'independently requested but unavailable target bytes')
        f['aqr']=c.encode(f['aq'],QUERY)
        f['ar'].update(child_request_digest=f['aq']['child_request_digest'],request_digest=c.digest(f['aqr']));refresh_cut(f['ar']);f['arr']=c.encode(f['ar'],RESPONSE)
        self.assertEqual(read(f,creation_proposal=None).reason,'missing-creation-proposal')
        v=copy.deepcopy(f['ar']);v['child_request_digest']=c.digest(b'contradicting query target bytes');refresh_cut(v)
        with self.assertRaisesRegex(c.Rejection,'read-scope-binding'):read(f,creation_proposal=None,spawn_authorization_read=c.encode(v,RESPONSE))

    def test_query_read_and_existing_carriers_decode_once_without_authority_cache(self):
        f=authorization_bundle('grandchild')
        with patch.object(c,'decode',wraps=c.decode) as decode:self.assertEqual(read(f).reason,FINAL)
        kinds=[x.args[1] for x in decode.call_args_list]
        for kind in (QUERY,RESPONSE,'ParentRunContent','ParentReadQuery','ParentReadCandidate','ExecutionCreationProposal','SpawnProposalBasis'):
            self.assertEqual(kinds.count(kind),1,kind)
        self.assertEqual(kinds.count('GrantContent'),4)

    def test_oad_scope_context_digest_reuse_fails_with_changed_query(self):
        f=authorization_bundle();old=f['q'];f['q']=copy.deepcopy(old);f['q']['context']['purpose']='a different consumer read'
        f['r']=reply(f['q'])
        # Older independent spawn basis still binds the original full query bytes.
        with self.assertRaisesRegex(c.Rejection,'spawn-basis-request-binding'):read(f)
