"""Independent original request/source inventory fixtures; no real OAD issuance."""
import copy
from functools import lru_cache
import unittest
from unittest.mock import patch
import grant_read as c
from fixtures import source,bound
from test_grant_proposal import recut_proposal
from test_spawn_authorization_read import authorization_bundle,rebind_outer,refresh_cut,read as prior_read,QUERY,RESPONSE

REQUEST='SpawnAuthorizationRequest'
CONTENT='SpawnAuthorizationContent'
EXPECTATION='SpawnAuthorizationExpectation'
FINAL='spawn-authorization-source-authentication-currentness-unproven'
BP03='BP03 Authorization Authority'


@lru_cache(maxsize=2)
def _seed(kind):
    return authorization_bundle(kind)


def expected_inventory(request,cuts):
    # Independent, explicit role enumeration; do not call the production inventory walker.
    refs=[request[k] for k in ('target','proposal','source_command','expected_current_predecessor')]
    refs += [x['grant'] for x in request['parent_grants']]
    for value in request['sources'].values():refs += value if type(value) is list else [value]
    for bounds in (request['bounds'],request['child']['bounds']):
        refs += [x['source'] for x in bounds.values() if not c.native.is_gap(x)]
    if not c.native.is_gap(cuts):refs += [x['source'] for x in cuts]
    refs=[x for x in refs if not c.native.is_gap(x)]
    return [x for _,x in sorted({c.common.canonical_json(x):x for x in refs}.items())]


def seal(f,value):
    raw=c.common.canonical_json(value)
    ref=c.native.content_reference(value,raw,c)
    f['bodies'][-1]['sources']['authorization_inputs']=[copy.deepcopy(ref)]
    f['b']['expected_spawn_authorization']=copy.deepcopy(ref)
    f['aq']['requested']=copy.deepcopy(ref)
    rebind_outer(f)
    f['e'].update(requested=copy.deepcopy(ref),grant_request_digest=c.digest(c.encode(f['q'],'GrantReadQuery')))
    f.update(ac=value,acraw=raw,eraw=c.encode(f['e'],EXPECTATION))
    return f


def content_bundle(kind='child',*,original_change=None,content_change=None,expectation_change=None,proposal_change=None):
    f=copy.deepcopy(_seed(kind));child=f['bodies'][-1]
    if proposal_change:
        proposal_change(f['p']);recut_proposal(f['p']);f['praw']=c.encode(f['p'],'ExecutionCreationProposal')
        child['sources']['proposal']=c.proposal_ref(f['praw']);f['aq']['proposal']=c.proposal_ref(f['praw'])
        f['aq']['child_request_digest']=c.digest(c.common.canonical_json(f['p']['targets']['child']));rebind_outer(f)
    req=dict(encoding='veronica-parent-spawn-authorization-request-jcs-v1',operation='spawn',
             lineage=copy.deepcopy(child['actor']['lineage']),actor=copy.deepcopy(child['actor']),
             workorder=copy.deepcopy(child['key']['workorder']),root=copy.deepcopy(child['root']),parent=copy.deepcopy(child['direct_parent']),
             target=copy.deepcopy(f['b']['expected_parent_current']),parent_grants=copy.deepcopy(child['ancestors']),proposal=c.proposal_ref(f['praw']),
             child=copy.deepcopy(f['p']['targets']['child']),purpose='authorize-one-parent-spawn',operation_boundary='BP01-spawn-apply',
             bounds={k:bound('original-oad-'+k,{'original_authorizing_bound':k}) for k in child['bounds']},
             source_command=source('fixture-authorization-command','original-authorize-spawn',BP03),
             sources=dict(commercial_grant=source('ExecutionGrantSnapshot','original-oad-commercial',BP03),
                          issuer_status=source('ExecutionGrantStatusSnapshot','original-oad-status',BP03),
                          actor_source=source('fixture-original-actor','original-oad-actor'),
                          capability_port=source('fixture-original-port','original-oad-port'),
                          capability_profile=source('fixture-original-profile','original-oad-profile'),
                          lineage_inputs=[source('fixture-original-lineage','original-oad-lineage')],
                          lifecycle_inputs=[source('fixture-original-lifecycle','original-oad-lifecycle')],
                          policy_inputs=[source('fixture-original-policy','original-oad-policy')],
                          authorization_inputs=[source('fixture-original-authority','original-oad-authority',BP03)]),
             idempotency_identity='original-authorizing-idempotency',payload_digest=c.digest(b'original-authorizing-request-payload'),
             expected_current_predecessor=source('fixture-original-predecessor','original-oad-predecessor',BP03))
    cuts=[dict(source=source('fixture-original-cut-source','independent-active-context'),encoding='fixture-original-source-cut',locator='original-owner-cut')]
    if original_change:original_change(req,cuts)
    # Caller expectations are fixed before any mutation of the submitted content.
    e=dict(encoding='veronica-parent-spawn-authorization-expectation-jcs-v1',grant_request_digest=c.digest(c.encode(f['q'],'GrantReadQuery')),
           requested=copy.deepcopy(f['b']['expected_spawn_authorization']),request_digest=c.digest(c.common.canonical_json(req)),
           source_set_digest=c.digest(c.common.canonical_json(expected_inventory(req,cuts))))
    value=dict(encoding='veronica-parent-spawn-authorization-content-jcs-v1',type='OperationAuthorizationDecision',authority=BP03,
               identity=copy.deepcopy(f['b']['expected_spawn_authorization']['identity']),request=copy.deepcopy(req),
               outcome='authorized',reason='fixture-original-evaluation',source_cuts=copy.deepcopy(cuts))
    if content_change:content_change(value)
    f['e']=e;seal(f,value)
    if expectation_change:expectation_change(f['e']);f['eraw']=c.encode(f['e'],EXPECTATION)
    return f


def read(f,**changes):
    args=dict(spawn_authorization_content=f['acraw'],spawn_authorization_expectation=f['eraw']);args.update(changes)
    return prior_read(f,**args)


class SpawnAuthorizationContentTests(unittest.TestCase):
    def test_full_root_parent_and_deep_native_candidates_never_authorize(self):
        for kind in ('child','grandchild'):
            f=content_bundle(kind);out=read(f)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved',FINAL,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            self.assertEqual(c.decode(f['acraw'],CONTENT),f['ac'])
            self.assertEqual(c.authorization_content_ref(f['acraw']),f['e']['requested'])
            self.assertNotEqual(f['ac']['request']['bounds'],f['ac']['request']['child']['bounds'])
            for k in ('authorized','usable','authenticated'):self.assertNotIn(k,out.__dict__)

    def test_content_request_and_expectation_closed_required_fields(self):
        f=content_bundle()
        for kind,original in ((CONTENT,f['ac']),(REQUEST,f['ac']['request']),(EXPECTATION,f['e'])):
            for field in [*original,'current_head','key','authenticated','grant_request_digest']:
                v=copy.deepcopy(original)
                if field in v:del v[field]
                else:v[field]='forbidden-extra'
                with self.subTest(kind=kind,field=field),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_native_header_original_oad_kind_owner_version(self):
        f=content_bundle()
        for fault in ('type','authority','space','version'):
            v=copy.deepcopy(f['ac'])
            if fault=='type':v['type']='AgentRun'
            elif fault=='authority':v['authority']='BP01 Execution Authority'
            elif fault=='space':v['identity']['space']='WorkOrder'
            else:del v['identity']['revision']
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_native_bytes_are_not_report_request_or_payload_digest(self):
        f=content_bundle()
        for raw in (f['aqr'],f['arr'],c.encode(f['ac']['request'],REQUEST)):
            with self.assertRaises(c.Rejection):c.authorization_content_ref(raw)
        self.assertNotEqual(f['e']['requested']['digest'],f['ac']['request']['payload_digest'])
        self.assertNotEqual(f['e']['requested']['digest'],f['e']['request_digest'])
        with self.assertRaises(c.Rejection):read(f,spawn_authorization_content=b' '+f['acraw'])

    def test_missing_content_and_expectation_never_get_derived(self):
        f=content_bundle()
        self.assertEqual(read(f,spawn_authorization_content=None).reason,'missing-spawn-authorization-content')
        self.assertEqual(read(f,spawn_authorization_expectation=None).reason,'missing-spawn-authorization-expectation')
        self.assertEqual(read(f,spawn_authorization_content=None,spawn_authorization_expectation=None).reason,'missing-spawn-authorization-content')

    def test_expectation_metadata_checked_before_missing_body_or_read_negative(self):
        f=content_bundle();e=copy.deepcopy(f['e']);e['grant_request_digest']=c.digest(b'unrelated full request');raw=c.encode(e,EXPECTATION)
        for changes in ({'spawn_authorization_content':None},{'spawn_authorization_read':None}):
            with self.assertRaisesRegex(c.Rejection,'expectation-request-binding'):read(f,spawn_authorization_expectation=raw,**changes)
        ar=copy.deepcopy(f['ar']);ar.update(read_access='denied',currentness='unknown',cut=None)
        with self.assertRaisesRegex(c.Rejection,'expectation-request-binding'):read(f,spawn_authorization_expectation=raw,spawn_authorization_read=c.encode(ar,RESPONSE))

    def test_expectation_original_ref_scope_and_source_membership(self):
        f=content_bundle();e=copy.deepcopy(f['e']);e['requested']['digest']=c.digest(b'wrong independently chosen OAD')
        for missing in (None,'spawn_authorization_content','spawn_authorization_read_query'):
            changes={missing:None} if missing else {}
            with self.assertRaises(c.Rejection):read(f,spawn_authorization_expectation=c.encode(e,EXPECTATION),**changes)
        for fault in ('kind','owner','version'):
            e=copy.deepcopy(f['e'])
            if fault=='kind':e['requested']['type']=e['requested']['identity']['space']='AgentRun'
            elif fault=='owner':e['requested']['authority']='BP01 Execution Authority'
            else:del e['requested']['identity']['revision']
            with self.assertRaises(c.Rejection):c.encode(e,EXPECTATION)

    def test_independent_request_digest_covers_authorizing_fields_without_self_recompute(self):
        f=content_bundle()
        for field in ('purpose','operation_boundary','idempotency_identity','payload_digest','source_command','expected_current_predecessor'):
            v=copy.deepcopy(f['ac']);r=v['request']
            if field.endswith('digest'):r[field]=c.digest(b'changed original payload')
            elif field in ('source_command','expected_current_predecessor'):r[field]['digest']=c.digest(b'changed original ref')
            else:r[field]='changed-original-input'
            changed=seal(copy.deepcopy(f),v)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'native-request-digest-binding'):read(changed)

    def test_all_seven_operation_bounds_are_independently_expected(self):
        f=content_bundle()
        for name in f['ac']['request']['bounds']:
            v=copy.deepcopy(f['ac']);v['request']['bounds'][name]=bound('different-oad-'+name,{'changed':'bound'})
            with self.subTest(name=name),self.assertRaisesRegex(c.Rejection,'native-request-digest-binding'):read(seal(copy.deepcopy(f),v))

    def test_every_original_source_role_is_present_and_independently_expected(self):
        f=content_bundle()
        for name in f['ac']['request']['sources']:
            v=copy.deepcopy(f['ac']);del v['request']['sources'][name]
            with self.subTest(name=name),self.assertRaises(c.Rejection):c.encode(v,CONTENT)
            v=copy.deepcopy(f['ac']);slot=v['request']['sources'][name];ref=slot[0] if type(slot) is list else slot;ref['digest']=c.digest(b'changed original source')
            with self.subTest(name=name),self.assertRaisesRegex(c.Rejection,'native-request-digest-binding'):read(seal(copy.deepcopy(f),v))

    def test_independent_source_inventory_includes_cut_only_sources(self):
        f=content_bundle()
        self.assertEqual(c.spawn_authorization_native.inventory(f['ac'],c),expected_inventory(f['ac']['request'],f['ac']['source_cuts']))
        self.assertNotIn(f['ac']['source_cuts'][0]['source'],expected_inventory(f['ac']['request'],[]))
        for change in ('remove','add','rebind'):
            v=copy.deepcopy(f['ac'])
            if change=='remove':v['source_cuts']=[]
            elif change=='add':
                v['source_cuts'].append(dict(source=source('fixture-other-original-cut','extra'),encoding='fixture',locator='cut'))
                v['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
            else:v['source_cuts'][0]['source']['digest']=c.digest(b'changed original cut source')
            with self.subTest(change=change),self.assertRaisesRegex(c.Rejection,'native-source-set-binding'):read(seal(copy.deepcopy(f),v))

    def test_unknown_expectation_never_hides_another_known_digest_conflict(self):
        f=content_bundle();e=copy.deepcopy(f['e']);e.update(request_digest={'gap':'original request unknown'},source_set_digest=c.digest(b'wrong known inventory'))
        with self.assertRaisesRegex(c.Rejection,'native-source-set-binding'):read(f,spawn_authorization_expectation=c.encode(e,EXPECTATION))
        e=copy.deepcopy(f['e']);e.update(request_digest=c.digest(b'wrong known request'),source_set_digest={'gap':'original source inventory unknown'})
        with self.assertRaisesRegex(c.Rejection,'native-request-digest-binding'):read(f,spawn_authorization_expectation=c.encode(e,EXPECTATION))
        for name in ('request_digest','source_set_digest'):
            e=copy.deepcopy(f['e']);e[name]={'gap':'independent knowledge unknown'}
            self.assertEqual(read(f,spawn_authorization_expectation=c.encode(e,EXPECTATION)).reason,'spawn-authorization-native-required-input-gap')

    def test_each_source_gap_preserves_unknown_without_filling_from_inventory(self):
        for name in content_bundle()['ac']['request']['sources']:
            f=content_bundle(original_change=lambda r,cuts:r['sources'].update({name:{'gap':'original source unknown'}}))
            with self.subTest(name=name):self.assertEqual(read(f).reason,'spawn-authorization-native-required-input-gap')
        for name in ('target','proposal','source_command','expected_current_predecessor'):
            f=content_bundle(original_change=lambda r,cuts:r.update({name:{'gap':'original input unknown'}}))
            self.assertEqual(read(f).reason,'spawn-authorization-native-required-input-gap')

    def test_body_gap_cannot_hide_other_known_scope_mismatch(self):
        f=content_bundle();v=copy.deepcopy(f['ac']);v['request']['sources']['policy_inputs']={'gap':'policy unknown'}
        v['request']['child']['purpose']='wrong-known-child-purpose'
        with self.assertRaisesRegex(c.Rejection,'child-request-binding'):read(seal(f,v),spawn_authorization_expectation=None)

    def test_read_scopes_bind_native_actor_wo_root_parent_grants_and_child(self):
        for field in ('actor','workorder','root','parent','parent_grants','child'):
            f=content_bundle('grandchild');v=copy.deepcopy(f['ac']);r=v['request']
            if field=='actor':
                r['actor']['lineage']['tenant']['local_identity']='other';r['lineage']=copy.deepcopy(r['actor']['lineage'])
            elif field in ('workorder','root','parent'):
                r[field]['local_identity']='other-'+field;index=0 if field=='workorder' else 1 if field=='root' else -1
                r['parent_grants'][index]['target']=copy.deepcopy(r[field])
                if field=='parent':r['target']['identity']['local_identity']=r[field]['local_identity']
            elif field=='parent_grants':r['parent_grants'][0]['grant']['digest']=c.digest(b'wrong ancestor')
            else:r['child']['identity']['local_identity']='other-child'
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(seal(f,v),spawn_authorization_expectation=None)

    def test_native_target_and_proposal_known_ref_mismatch_precedes_missing_expectation(self):
        for field in ('target','proposal'):
            f=content_bundle();v=copy.deepcopy(f['ac']);v['request'][field]['digest']=c.digest(b'wrong exact upstream')
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(seal(f,v),spawn_authorization_expectation=None)

    def test_canonical_native_bytes_bound_to_independent_refs(self):
        f=content_bundle();v=copy.deepcopy(f['ac']);v['reason']='changed submitted bytes'
        with self.assertRaisesRegex(c.Rejection,'native-reference-binding'):read(f,spawn_authorization_content=c.encode(v,CONTENT))

    def test_three_outcomes_never_become_authoritative_wire_outcomes(self):
        for outcome,wire,reason in (('authorized','unresolved',FINAL),('denied','blocked','declared-spawn-authorization-denied'),('unresolved','unresolved','declared-spawn-authorization-unresolved')):
            f=content_bundle(content_change=lambda v:v.update(outcome=outcome));out=read(f)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),(wire,reason,'unverified_source_candidate'))
        f=content_bundle()
        for outcome in ('granted','requires_approval','succeeded',None):
            v=copy.deepcopy(f['ac']);v['outcome']=outcome
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_native_denial_needs_independent_expectation_and_required_knowledge(self):
        f=content_bundle(content_change=lambda v:v.update(outcome='denied'))
        self.assertEqual(read(f,spawn_authorization_expectation=None).reason,'missing-spawn-authorization-expectation')
        f=content_bundle(original_change=lambda r,cuts:r.update(expected_current_predecessor={'gap':'applicable predecessor unknown'}),content_change=lambda v:v.update(outcome='denied'))
        self.assertEqual(read(f).reason,'spawn-authorization-native-required-input-gap')

    def test_original_read_negative_unknown_or_missing_prevents_native_parse(self):
        for fault,reason in (('denied','reported-spawn-authorization-read-denied'),('noncurrent','reported-spawn-authorization-noncurrent'),('unknown','spawn-authorization-current-knowledge-incomplete'),('missing','missing-spawn-authorization-current-read')):
            f=content_bundle();ar=copy.deepcopy(f['ar'])
            if fault=='denied':ar.update(read_access='denied',currentness='unknown',cut=None)
            elif fault=='noncurrent':ar['currentness']='reported_noncurrent'
            else:ar['currentness']='unknown'
            with patch.object(c,'decode',wraps=c.decode) as decode:
                out=read(f,spawn_authorization_content=b'not native JSON',spawn_authorization_read=None if fault=='missing' else c.encode(ar,RESPONSE))
            self.assertEqual(out.reason,reason);self.assertNotIn(CONTENT,[x.args[1] for x in decode.call_args_list])

    def test_read_source_gap_also_prevents_native_parsing(self):
        f=content_bundle();ar=copy.deepcopy(f['ar']);ar['gaps']=['original source knowledge unavailable']
        with patch.object(c,'decode',wraps=c.decode) as decode:out=read(f,spawn_authorization_read=c.encode(ar,RESPONSE),spawn_authorization_content=b'bad native')
        self.assertEqual(out.reason,'spawn-authorization-read-source-gap');self.assertNotIn(CONTENT,[x.args[1] for x in decode.call_args_list])

    def test_native_source_roles_keep_original_known_owners(self):
        f=content_bundle()
        for role in ('commercial_grant','issuer_status'):
            v=copy.deepcopy(f['ac']);v['request']['sources'][role]['authority']='BP01 Execution Authority'
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        for role in ('capability_port','capability_profile','actor_source','lineage_inputs','lifecycle_inputs','policy_inputs'):
            v=copy.deepcopy(f['ac']);bad=copy.deepcopy(f['b']['expected_spawn_authorization'])
            v['request']['sources'][role]=[bad] if role.endswith('inputs') else bad
            with self.subTest(role=role),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_source_duplicates_and_same_version_forks_reject(self):
        f=content_bundle();v=copy.deepcopy(f['ac']);v['request']['sources']['policy_inputs']*=2
        with self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        v=copy.deepcopy(f['ac']);ref=copy.deepcopy(v['request']['sources']['policy_inputs'][0]);ref['digest']=c.digest(b'fork')
        v['source_cuts']=[dict(source=ref,encoding='fixture',locator='cut')]
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):c.encode(v,CONTENT)

    def test_cut_list_is_independent_of_historical_ref_and_unknown_cut_is_explicit(self):
        f=content_bundle();pred=f['ac']['request']['expected_current_predecessor']
        self.assertNotIn(pred,[x['source'] for x in f['ac']['source_cuts']]);self.assertEqual(read(f).reason,FINAL)
        f=content_bundle(original_change=lambda r,cuts:cuts.clear());self.assertEqual(read(f).reason,FINAL)
        f=content_bundle();v=copy.deepcopy(f['ac']);v['source_cuts']={'gap':'original cuts unknown'};f=seal(f,v)
        e=copy.deepcopy(f['e']);e['source_set_digest']={'gap':'original inventory unknown'}
        self.assertEqual(read(f,spawn_authorization_expectation=c.encode(e,EXPECTATION)).reason,'spawn-authorization-native-required-input-gap')

    def test_cut_only_refs_have_same_fork_self_future_transport_guards(self):
        f=content_bundle()
        for fault in ('self','future-grant','future-child','transport'):
            v=copy.deepcopy(f['ac'])
            if fault=='self':ref=dict(type='OperationAuthorizationDecision',authority=BP03,identity=copy.deepcopy(v['identity']),digest=c.digest(b'current self source'))
            elif fault=='future-grant':ref=copy.deepcopy(f['q']['requested']['grant'])
            elif fault=='future-child':ref=dict(type='AgentRun',authority='BP01 Execution Authority',identity=dict(f['aq']['child'],revision='future-child'),digest=c.digest(b'future'))
            else:ref=source('SpawnProposalBasis','post-read-wrapper')
            v['source_cuts']=[dict(source=ref,encoding='fixture',locator='cut')]
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_cut_only_execution_sources_keep_bp01_owner_and_exact_version(self):
        f=content_bundle()
        for fault in ('owner','version'):
            v=copy.deepcopy(f['ac'])
            ref=source('AgentRun','other-existing-run','BP01 Execution Authority')
            if fault=='owner':ref['authority']='BP03 Authorization Authority'
            else:del ref['identity']['revision']
            v['source_cuts']=[dict(source=ref,encoding='fixture',locator='cut')]
            with self.subTest(fault=fault),self.assertRaisesRegex(c.Rejection,'execution-source-owner-version'):c.encode(v,CONTENT)

    def test_native_request_never_embeds_post_read_digests_or_transport_sources(self):
        f=content_bundle()
        for field in ('grant_request_digest','spawn_basis_digest','current_head','key','comparison'):
            v=copy.deepcopy(f['ac']);v['request'][field]=c.digest(b'forbidden')
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        for kind in ('GrantReadQuery','SpawnAuthorizationReadCandidate','SpawnAuthorizationExpectation','SpawnAuthorizationRequest'):
            v=copy.deepcopy(f['ac']);v['request']['sources']['authorization_inputs']=[source(kind,'post-source-wrapper')]
            with self.subTest(kind=kind),self.assertRaisesRegex(c.Rejection,'transport-source'):c.encode(v,CONTENT)

    def test_future_child_grant_and_execution_reject_from_every_source_bearing_position(self):
        f=content_bundle()
        for where in ('source','bound','child-bound','predecessor'):
            for ref in (f['q']['requested']['grant'],dict(type='AgentRun',authority='BP01 Execution Authority',identity=dict(f['aq']['child'],revision='future'),digest=c.digest(b'future'))):
                v=copy.deepcopy(f['ac']);r=v['request']
                if where=='source':r['sources']['authorization_inputs']=[copy.deepcopy(ref)]
                elif where in ('bound','child-bound'):
                    b=r['bounds'] if where=='bound' else r['child']['bounds'];b['purpose']['source']=copy.deepcopy(ref)
                else:r['expected_current_predecessor']=copy.deepcopy(ref)
                with self.subTest(where=where,kind=ref['type']),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_only_explicit_older_predecessor_can_name_own_history(self):
        f=content_bundle();v=copy.deepcopy(f['ac']);pred=dict(type='OperationAuthorizationDecision',authority=BP03,
            identity=dict(v['identity'],revision='original-predecessor-version'),digest=c.digest(b'original exact predecessor'))
        v['request']['expected_current_predecessor']=pred;c.encode(v,CONTENT)
        w=copy.deepcopy(v);other=copy.deepcopy(pred);other['identity']['revision']='unselected-own-history';w['request']['sources']['authorization_inputs']=[other]
        with self.assertRaisesRegex(c.Rejection,'self-source'):c.encode(w,CONTENT)
        v['request']['expected_current_predecessor']=dict(pred,identity=copy.deepcopy(v['identity']))
        with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_no_first_absence_or_unselected_predecessor_exemption_is_invented(self):
        f=content_bundle()
        for value in (None,{'comparison':'expected_absence'},{'not_applicable':True}):
            v=copy.deepcopy(f['ac']);v['request']['expected_current_predecessor']=value
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        f=content_bundle(original_change=lambda r,cuts:r.update(expected_current_predecessor={'gap':'original predecessor applicability unresolved'}))
        self.assertEqual(read(f).reason,'spawn-authorization-native-required-input-gap')

    def test_nonversioned_unselected_source_stays_unresolved_not_implicitly_current(self):
        def change(r,cuts):r['sources']['policy_inputs'][0]['identity'].pop('revision')
        f=content_bundle(original_change=change);self.assertEqual(read(f).reason,'spawn-authorization-native-required-input-gap')

    def test_original_cut_tag_locator_pair_and_order_are_not_a_read_cut(self):
        f=content_bundle()
        for fault in ('pair','duplicate','read-cut'):
            v=copy.deepcopy(f['ac'])
            if fault=='pair':v['source_cuts'][0]['locator']=None
            elif fault=='duplicate':v['source_cuts']*=2
            else:v['source_cuts']=[copy.deepcopy(f['ar']['cut'])]
            with self.subTest(fault=fault),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_bound_payload_canonical_digest_and_unicode_guards(self):
        f=content_bundle()
        for bounds in ('bounds','child'):
            v=copy.deepcopy(f['ac']);b=v['request']['bounds'] if bounds=='bounds' else v['request']['child']['bounds'];b['time']['payload_digest']=c.digest(b'wrong opaque bytes')
            with self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        for raw in (b' '+f['acraw'],b'\xef\xbb\xbf'+f['acraw'],f['acraw'].replace(b'{',b'{"type":"OperationAuthorizationDecision",',1),b' '*65537):
            with self.assertRaises(c.Rejection):read(f,spawn_authorization_content=raw)
        v=copy.deepcopy(f['ac']);v['reason']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_body_and_proposal_child_bound_gap_is_never_filled(self):
        f=content_bundle(original_change=lambda r,cuts:r['child']['bounds'].update(capability={'gap':'original child capability unknown'}))
        self.assertEqual(read(f).reason,'spawn-authorization-native-required-input-gap')
        # Missing original request knowledge is independent of known other fields.
        f=content_bundle();v=copy.deepcopy(f['ac']);v['request']['child']['bounds']['capability']={'gap':'submitted capability unknown'}
        self.assertEqual(read(seal(f,v),spawn_authorization_expectation=None).reason,'missing-spawn-authorization-expectation')

    def test_known_native_body_conflict_is_not_hidden_by_proposal_bound_gap(self):
        f=content_bundle(proposal_change=lambda p:p['targets']['child']['bounds'].update(capability={'gap':'proposal capability unknown'}),
                         original_change=lambda r,cuts:r['child']['bounds'].update(capability=bound('independent-known-B',{'known':'B'})))
        self.assertNotEqual(f['ac']['request']['child']['bounds']['capability'],f['bodies'][-1]['bounds']['capability'])
        with self.assertRaisesRegex(c.Rejection,'authorization-native-body-child-bound-binding'):read(f)

    def test_known_native_proposal_conflict_is_not_hidden_by_body_bound_gap(self):
        f=content_bundle(original_change=lambda r,cuts:r['child']['bounds'].update(capability=bound('independent-known-B',{'known':'B'})))
        f['bodies'][-1]['bounds']['capability']={'gap':'Grant body capability unknown'};seal(f,f['ac'])
        with self.assertRaisesRegex(c.Rejection,'authorization-native-child-bound-binding'):read(f)
        # Missing proposal remains an original read/context guard, not permission to parse native bytes.
        with patch.object(c,'decode',wraps=c.decode) as decode:out=read(f,creation_proposal=None)
        self.assertEqual(out.reason,'missing-creation-proposal')
        self.assertNotIn(CONTENT,[x.args[1] for x in decode.call_args_list])

    def test_native_known_scope_conflict_precedes_missing_expectation_and_parent_unknown(self):
        f=content_bundle();v=copy.deepcopy(f['ac']);v['request']['child']['purpose']='wrong known target'
        with self.assertRaisesRegex(c.Rejection,'child-request-binding'):read(seal(f,v),spawn_authorization_expectation=None,parent_read=None,parent_content=None)

    def test_original_parent_missing_and_negative_precedence_remain(self):
        f=content_bundle()
        self.assertEqual(read(f,parent_read=None).reason,'missing-parent-current-read')
        pr=copy.deepcopy(f['pr']);pr.update(read_access='denied',status='unknown',head=None,reported_head_phase=None,cut=None)
        self.assertEqual(read(f,parent_read=c.encode(pr,'ParentReadCandidate')).reason,'reported-parent-read-denied')

    def test_initial_profile_rejects_extra_native_or_expectation(self):
        from test_grant_proposal import initial_bundle
        from test_grant_values import expectation
        f=content_bundle();q,r,_,raws,_,praw=initial_bundle()
        for field,raw in (('spawn_authorization_content',f['acraw']),('spawn_authorization_expectation',f['eraw'])):
            with self.assertRaisesRegex(c.Rejection,'unexpected-authorization-native-input'):
                c.assess(c.encode(q,'GrantReadQuery'),c.encode(r,'GrantReadCandidate'),source_contents=raws,
                    value_expectations=[c.encode(expectation(q),'GrantValueExpectation')],creation_proposal=praw,**{field:raw})

    def test_full_chain_decodes_each_carrier_once(self):
        f=content_bundle('grandchild')
        with patch.object(c,'decode',wraps=c.decode) as decode:self.assertEqual(read(f).reason,FINAL)
        kinds=[x.args[1] for x in decode.call_args_list]
        for kind in (CONTENT,EXPECTATION,QUERY,RESPONSE,'ParentReadQuery','ParentReadCandidate','ParentRunContent','ExecutionCreationProposal','SpawnProposalBasis'):
            self.assertEqual(kinds.count(kind),1,kind)
        self.assertEqual(kinds.count('GrantContent'),4)
        self.assertEqual(kinds.count(REQUEST),0)
