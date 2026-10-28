"""Untrusted status projections; all expected source inputs precede mutations."""
import copy
import unittest
from unittest.mock import patch
from fixtures import c, source, identity
from test_commercial_grant import bundle as commercial_bundle, read as commercial_read, change_oad, GAP

CONTENT, CUT, EXPECTATION = c.commercial.STATUS_CONTENT, c.commercial.STATUS_CUT, c.commercial.STATUS_EXPECTATION


def bundle(kind='child', *, status_change=None):
    f=commercial_bundle(kind)
    status=dict(encoding='veronica-commercial-grant-status-projection-jcs-v1',
        type='ExecutionGrantStatusSnapshot', authority='BP03 Authorization Authority',
        identity=dict(identity('ExecutionGrantStatusSnapshot','independent-status-projection'),revision='projection-status-rev'),
        lineage=copy.deepcopy(f['cg']['lineage']),issuer_source=copy.deepcopy(f['cg']['issuer_source']),
        status_source=dict(issuer=copy.deepcopy(f['cg']['issuer_source']['issuer']),
            identity=dict(identity('fixture-original-BA-status-record','issuer-status-record','fixture-BA-status-namespace'),revision='independent-status-rev'),
            payload_digest=c.digest(b'original issuer status payload, not original Grant or projection')),
        observation_reason='fixture-status-observation',verification_reason='fixture-status-verification',
        applicability_inputs={k:source('fixture-status-'+k,'original-status-'+k) for k in f['cg']['applicability_inputs']})
    if status_change:status_change(status)
    raw=c.encode(status,CONTENT);selected=c.native.content_reference(status,raw,c)
    cut=dict(encoding=c.commercial.STATUS_CUT_ENCODING,source=copy.deepcopy(selected),lineage=copy.deepcopy(status['lineage']),
             issuer_source=copy.deepcopy(status['issuer_source']),status_source=copy.deepcopy(status['status_source']),position='opaque-original-status-position')
    cutraw=c.encode(cut,CUT)
    def original(v):
        v['request']['sources']['issuer_status']=copy.deepcopy(selected)
        v['source_cuts'].append(dict(source=copy.deepcopy(selected),encoding=c.commercial.STATUS_CUT_ENCODING,locator=c.digest(cutraw)))
        v['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
    f=change_oad(f,original)
    # Independent fixture oracle fixed before later submitted-body or cut changes.
    expectation=dict(encoding='veronica-commercial-grant-status-expectation-jcs-v1',
        grant_request_digest=c.digest(c.encode(f['q'],'GrantReadQuery')),authorization=copy.deepcopy(f['e']['requested']),
        requested=copy.deepcopy(selected),lineage=copy.deepcopy(status['lineage']),issuer_source=copy.deepcopy(status['issuer_source']),
        status_source=copy.deepcopy(status['status_source']),applicability_inputs=copy.deepcopy(status['applicability_inputs']),original_cut=copy.deepcopy(cut))
    f.update(sc=status,scraw=raw,st=cut,straw=cutraw,se=expectation,seraw=c.encode(expectation,EXPECTATION))
    return f


def read(f,**changes):
    args=dict(issuer_status_content=f['scraw'],issuer_status_cut=f['straw'],issuer_status_expectation=f['seraw']);args.update(changes)
    return commercial_read(f,**args)


def select_oad(f,mutate):
    f=change_oad(f,mutate)
    f['se'].update(authorization=copy.deepcopy(f['e']['requested']),grant_request_digest=c.digest(c.encode(f['q'],'GrantReadQuery')))
    f['seraw']=c.encode(f['se'],EXPECTATION)
    return f


class IssuerStatusTests(unittest.TestCase):
    def test_root_and_deep_joint_candidates_remain_unverified(self):
        for kind in ('child','grandchild'):
            f=bundle(kind);out=read(f)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved',c.commercial.STATUS_FINAL,'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            for field in ('authorized','authenticated','usable'):self.assertNotIn(field,out.__dict__)
            self.assertEqual(f['sc']['issuer_source'],f['cg']['issuer_source'])
            self.assertNotEqual(f['sc']['status_source']['identity']['revision'],f['sc']['issuer_source']['identity']['revision'])
            self.assertNotEqual(f['sc']['status_source']['payload_digest'],f['sc']['issuer_source']['payload_digest'])

    def test_status_content_cut_expectation_are_closed_and_required(self):
        f=bundle()
        for kind,value in ((CONTENT,f['sc']),(CUT,f['st']),(EXPECTATION,f['se'])):
            for field in (*value,'head','key','current','status','outcome','authenticated'):
                v=copy.deepcopy(value)
                if field in v:del v[field]
                else:v[field]='invented'
                with self.subTest(kind=kind,field=field),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_original_status_source_fields_are_closed_required_and_versioned(self):
        f=bundle()
        for field in (*f['sc']['status_source'],'extra'):
            v=copy.deepcopy(f['sc'])
            if field in v['status_source']:del v['status_source'][field]
            else:v['status_source'][field]='extra'
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        v=copy.deepcopy(f['sc']);del v['status_source']['identity']['revision']
        with self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_status_projection_header_kind_owner_revision(self):
        f=bundle()
        for field in ('type','authority','encoding','space','revision'):
            v=copy.deepcopy(f['sc'])
            if field=='space':v['identity']['space']='ExecutionGrantSnapshot'
            elif field=='revision':del v['identity']['revision']
            else:v[field]='wrong'
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(f,issuer_status_content=c.common.canonical_json(v))

    def test_status_original_issuer_cannot_switch_ba(self):
        f=bundle()
        for kind,value in ((CONTENT,f['sc']),(CUT,f['st']),(EXPECTATION,f['se'])):
            v=copy.deepcopy(value);v['status_source']['issuer']['local_identity']='another-BA'
            with self.subTest(kind=kind),self.assertRaisesRegex(c.Rejection,'original-issuer-binding'):c.encode(v,kind)

    def test_veronica_projection_execution_and_transport_cannot_be_original_ba_status_source(self):
        f=bundle()
        for kind,value in ((CONTENT,f['sc']),(CUT,f['st']),(EXPECTATION,f['se'])):
            for space in ('ExecutionGrantStatusSnapshot','ExecutionGrantSnapshot','AgentRun','AgentRunCapabilityGrant','OperationAuthorizationDecision','CommercialGrantStatusExpectation'):
                v=copy.deepcopy(value);v['status_source']['identity']['space']=space
                with self.subTest(kind=kind,space=space),self.assertRaisesRegex(c.Rejection,'original-source-role'):c.encode(v,kind)

    def test_original_status_namespace_and_revision_are_preserved_not_inferred(self):
        f=bundle();decoded=c.decode(f['scraw'],CONTENT)
        self.assertEqual(decoded['status_source']['identity'],f['sc']['status_source']['identity'])
        self.assertNotEqual(decoded['status_source']['identity']['space'],'ExecutionGrant')
        self.assertNotEqual(decoded['status_source']['identity'],decoded['identity'])
        self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)

    def test_each_independent_original_status_identity_revision_payload_is_bound(self):
        for field in ('space','namespace_owner','local_identity','revision','payload_digest'):
            f=bundle();e=copy.deepcopy(f['se']);e['original_cut']=copy.deepcopy(GAP)
            if field=='payload_digest':e['status_source'][field]=c.digest(b'wrong independent status payload')
            else:e['status_source']['identity'][field]='different-'+field
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'source-expectation-binding'):read(f,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_same_issuer_lineage_but_different_original_grant_revision_or_digest_rejects(self):
        for field in ('revision','payload_digest'):
            def change(v):
                if field=='revision':v['issuer_source']['identity']['revision']='another-original-Grant-revision'
                else:v['issuer_source']['payload_digest']=c.digest(b'another original Grant payload')
            f=bundle(status_change=change)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'commercial-source-binding'):read(f)

    def test_status_lineage_cannot_substitute_another_client_tenant_principal(self):
        for field in ('client_application','tenant','principal'):
            f=bundle();e=copy.deepcopy(f['se']);e['lineage'][field]['local_identity']='other';e['original_cut']=copy.deepcopy(GAP)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'commercial-source-binding'):read(f,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_missing_status_carriers_are_not_built_from_other_carriers(self):
        f=bundle()
        for field,reason in (('issuer_status_content','missing-issuer-status-content'),('issuer_status_cut','missing-issuer-status-original-cut'),('issuer_status_expectation','missing-issuer-status-expectation')):
            self.assertEqual(read(f,**{field:None}).reason,reason)

    def test_missing_commercial_preserves_its_reason_after_checking_status(self):
        f=bundle()
        self.assertEqual(read(f,commercial_grant_content=None).reason,'missing-commercial-grant-content')
        with self.assertRaises(c.Rejection):read(f,commercial_grant_content=None,issuer_status_content=b'not-json')

    def test_status_known_wrong_reference_is_not_hidden_by_missing_commercial_partner(self):
        f=bundle();v=copy.deepcopy(f['sc']);v['verification_reason']='changed';raw=c.encode(v,CONTENT)
        for field in ('commercial_grant_content','commercial_grant_cut','commercial_grant_expectation'):
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'content-reference-binding'):read(f,issuer_status_content=raw,**{field:None})

    def test_joint_relationship_uses_every_known_commercial_carrier(self):
        f=bundle(status_change=lambda v:v['issuer_source']['identity'].update(revision='wrong-original-Grant'))
        for missing in (('commercial_grant_content',),('commercial_grant_expectation',),('commercial_grant_content','commercial_grant_expectation')):
            with self.subTest(missing=missing),self.assertRaisesRegex(c.Rejection,'commercial-source-binding'):read(f,**{k:None for k in missing})

    def test_joint_relationship_checks_status_expectation_even_without_status_body_cut(self):
        f=bundle();e=copy.deepcopy(f['se']);e['original_cut']=copy.deepcopy(GAP);e['issuer_source']['payload_digest']=c.digest(b'wrong original Grant')
        with self.assertRaisesRegex(c.Rejection,'commercial-source-binding'):read(f,issuer_status_content=None,issuer_status_cut=None,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_status_expectation_query_precedes_missing_native_or_read(self):
        f=bundle();e=copy.deepcopy(f['se']);e['grant_request_digest']=c.digest(b'unrelated query');raw=c.encode(e,EXPECTATION)
        for changes in ({'spawn_authorization_read':None},{'spawn_authorization_content':None}):
            with self.assertRaisesRegex(c.Rejection,'expectation-query-binding'):read(f,issuer_status_expectation=raw,**changes)

    def test_independent_expectation_pair_conflict_precedes_missing_read_or_native_gap(self):
        for mode in ('missing-read','missing-native','native-gap'):
            f=bundle();changes={}
            if mode=='missing-read':changes['spawn_authorization_read']=None
            elif mode=='missing-native':changes['spawn_authorization_content']=None
            else:f=select_oad(f,lambda v:v['request']['sources'].update(policy_inputs=copy.deepcopy(GAP)))
            e=copy.deepcopy(f['se']);e['original_cut']=copy.deepcopy(GAP);e['issuer_source']['payload_digest']=c.digest(b'known wrong independent original Grant')
            with self.subTest(mode=mode),self.assertRaisesRegex(c.Rejection,'commercial-source-binding'):read(f,issuer_status_expectation=c.encode(e,EXPECTATION),**changes)

    def test_independent_expected_source_fork_is_checked_before_original_read(self):
        f=bundle();e=copy.deepcopy(f['se']);ref=copy.deepcopy(f['ce']['applicability_inputs']['freshness']);ref['digest']=c.digest(b'known expected cross-source fork')
        e['applicability_inputs']['expiry']=ref
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):read(f,spawn_authorization_read=None,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_status_expectation_oad_source_selection_are_independent(self):
        for field in ('authorization','requested'):
            f=bundle();e=copy.deepcopy(f['se']);e[field]['digest']=c.digest(b'other selection')
            if field=='requested':e['original_cut']=copy.deepcopy(GAP)
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(f,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_known_status_selection_conflict_is_not_hidden_by_native_gap(self):
        f=bundle();f=select_oad(f,lambda v:v['request']['sources'].update(policy_inputs=copy.deepcopy(GAP)))
        e=copy.deepcopy(f['se']);e['requested']['digest']=c.digest(b'wrong selected status');e['original_cut']=copy.deepcopy(GAP)
        with self.assertRaisesRegex(c.Rejection,'expectation-source-binding'):read(f,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_body_status_source_gap_is_not_filled_from_expectation(self):
        known=bundle()['sc']['status_source'];f=bundle(status_change=lambda v:v.update(status_source=copy.deepcopy(GAP)))
        e=copy.deepcopy(f['se']);e.update(status_source=copy.deepcopy(known),original_cut=copy.deepcopy(GAP))
        self.assertEqual(read(f,issuer_status_expectation=c.encode(e,EXPECTATION)).reason,'issuer-status-required-input-gap')

    def test_expected_status_source_gap_never_proves_current(self):
        f=bundle();e=copy.deepcopy(f['se']);e.update(status_source=copy.deepcopy(GAP),original_cut=copy.deepcopy(GAP))
        self.assertEqual(read(f,issuer_status_expectation=c.encode(e,EXPECTATION)).reason,'issuer-status-required-input-gap')

    def test_gap_in_one_dimension_cannot_hide_another_known_applicability_conflict(self):
        f=bundle();e=copy.deepcopy(f['se']);e.update(status_source=copy.deepcopy(GAP),original_cut=copy.deepcopy(GAP))
        e['applicability_inputs']['freshness']=copy.deepcopy(GAP);e['applicability_inputs']['revocation']['digest']=c.digest(b'known conflict')
        with self.assertRaisesRegex(c.Rejection,'applicability-binding'):read(f,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_all_four_applicability_dimensions_have_independent_expectations(self):
        for role in bundle()['sc']['applicability_inputs']:
            f=bundle();e=copy.deepcopy(f['se']);e['applicability_inputs'][role]['digest']=c.digest(b'known wrong input')
            with self.subTest(role=role),self.assertRaisesRegex(c.Rejection,'applicability-binding'):read(f,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_each_body_applicability_gap_remains_unknown(self):
        for role in ('freshness','expiry','supersession','revocation'):
            f=bundle(status_change=lambda v:v['applicability_inputs'].update({role:copy.deepcopy(GAP)}))
            self.assertEqual(read(f).reason,'issuer-status-required-input-gap')

    def test_status_cut_has_its_own_profile_and_original_locator(self):
        for field in ('encoding','locator'):
            f=bundle()
            def change(v):next(x for x in v['source_cuts'] if x['source']==f['se']['requested'])[field]='wrong-original-status-cut'
            f=select_oad(f,change)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'issuer-status-original-cut-binding'):read(f)

    def test_commercial_and_read_cuts_cannot_be_status_cut(self):
        f=bundle()
        for raw in (f['ccraw'],c.common.canonical_json(f['ar']['cut'])):
            with self.assertRaises(c.Rejection):read(f,issuer_status_cut=raw)

    def test_missing_original_status_cut_stays_gap(self):
        f=bundle();f=select_oad(f,lambda v:v.update(source_cuts=[x for x in v['source_cuts'] if x['source']!=f['se']['requested']]))
        self.assertEqual(read(f).reason,'issuer-status-required-input-gap')

    def test_null_original_status_cut_blocks_new_content_parsing(self):
        f=bundle();f=select_oad(f,lambda v:next(x for x in v['source_cuts'] if x['source']==f['se']['requested']).update(encoding=None,locator=None))
        with patch.object(c,'decode',wraps=c.decode) as decode:out=read(f,issuer_status_content=b'not-json',issuer_status_cut=b'not-json')
        self.assertEqual(out.reason,'spawn-authorization-native-required-input-gap')
        self.assertFalse(any(x.args[1] in (CONTENT,CUT) for x in decode.call_args_list))

    def test_known_cut_source_conflict_precedes_missing_body_and_cut_expectation_gap(self):
        for field in ('revision','payload_digest'):
            f=bundle();cut=copy.deepcopy(f['st'])
            if field=='revision':cut['status_source']['identity']['revision']='other-known-status-revision'
            else:cut['status_source']['payload_digest']=c.digest(b'other-known-status-payload')
            raw=c.encode(cut,CUT);f=select_oad(f,lambda v:next(x for x in v['source_cuts'] if x['source']==cut['source']).update(locator=c.digest(raw)))
            e=copy.deepcopy(f['se']);e['original_cut']=copy.deepcopy(GAP)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'cut-source-expectation-binding'):read(f,issuer_status_content=None,issuer_status_cut=raw,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_body_gap_does_not_hide_known_cut_expectation_status_conflict(self):
        known=bundle()['sc']['status_source'];f=bundle(status_change=lambda v:v.update(status_source=copy.deepcopy(GAP)))
        cut=copy.deepcopy(f['st']);cut['status_source']=copy.deepcopy(known);raw=c.encode(cut,CUT)
        f=select_oad(f,lambda v:next(x for x in v['source_cuts'] if x['source']==cut['source']).update(locator=c.digest(raw)))
        e=copy.deepcopy(f['se']);e.update(original_cut=copy.deepcopy(GAP),status_source=copy.deepcopy(known));e['status_source']['payload_digest']=c.digest(b'other-known-status-payload')
        with self.assertRaisesRegex(c.Rejection,'cut-source-expectation-binding'):read(f,issuer_status_cut=raw,issuer_status_expectation=c.encode(e,EXPECTATION))

    def test_cut_expectation_known_fields_compare_even_with_gap_status_source(self):
        f=bundle();e=copy.deepcopy(f['se']);e['original_cut']['status_source']=copy.deepcopy(GAP);e['original_cut']['position']='wrong-position'
        raw=c.encode(e,EXPECTATION)
        with self.assertRaises(c.Rejection):read(f,issuer_status_expectation=raw)

    def test_status_self_history_future_and_transport_dependencies_reject(self):
        f=bundle()
        for ref in (f['se']['requested'],f['se']['authorization'],f['q']['requested']['grant'],source('AgentRun','future','BP01 Execution Authority'),source('CommercialGrantStatusExpectation','transport')):
            v=copy.deepcopy(f['sc']);v['applicability_inputs']['expiry']=copy.deepcopy(ref)
            with self.subTest(kind=ref['type']),self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        v=copy.deepcopy(f['sc']);ref=copy.deepcopy(f['se']['requested']);ref['identity']['revision']='arbitrary-old';v['applicability_inputs']['expiry']=ref
        with self.assertRaisesRegex(c.Rejection,'self-source'):c.encode(v,CONTENT)

    def test_cross_projection_applicability_fork_rejects(self):
        ref=copy.deepcopy(commercial_bundle()['cg']['applicability_inputs']['freshness']);ref['digest']=c.digest(b'forked commercial input')
        f=bundle(status_change=lambda v:v['applicability_inputs'].update(freshness=copy.deepcopy(ref)))
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):read(f)

    def test_same_ba_original_source_version_cannot_have_two_payload_digests(self):
        def change(v):v['status_source'].update(identity=copy.deepcopy(v['issuer_source']['identity']),payload_digest=c.digest(b'forked original BA source version'))
        f=bundle(status_change=change)
        with self.assertRaisesRegex(c.Rejection,'original-source-conflict'):read(f)

    def test_known_typed_applicability_owner_cannot_be_reassigned(self):
        f=bundle();v=copy.deepcopy(f['sc']);v['applicability_inputs']['revocation']=source('ExecutionGrantStatusSnapshot','original-revocation','Provider')
        with self.assertRaisesRegex(c.Rejection,'known-source-owner'):c.encode(v,CONTENT)

    def test_original_oad_negative_or_missing_does_not_parse_either_projection(self):
        for mode in ('missing','denied','unknown'):
            f=bundle();args={}
            if mode=='missing':args['spawn_authorization_read']=None
            else:
                ar=copy.deepcopy(f['ar']);ar.update(read_access=mode,currentness='unknown',cut=None);args['spawn_authorization_read']=c.encode(ar,'SpawnAuthorizationReadCandidate')
            with patch.object(c,'decode',wraps=c.decode) as decode:read(f,commercial_grant_content=b'not-json',issuer_status_content=b'not-json',issuer_status_cut=b'not-json',**args)
            self.assertFalse(any(x.args[1] in (CONTENT,CUT,c.commercial.CONTENT) for x in decode.call_args_list))

    def test_native_outcome_is_not_reinterpreted_as_status(self):
        for outcome in ('denied','unresolved'):
            f=bundle();f=select_oad(f,lambda v:v.update(outcome=outcome))
            with patch.object(c,'decode',wraps=c.decode) as decode:out=read(f,issuer_status_content=b'not-json',issuer_status_cut=b'not-json')
            self.assertEqual(out.reason,'declared-spawn-authorization-'+outcome)
            self.assertFalse(any(x.args[1] in (CONTENT,CUT) for x in decode.call_args_list))

    def test_all_six_source_carriers_decode_once(self):
        f=bundle('grandchild')
        with patch.object(c,'decode',wraps=c.decode) as decode:self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        for kind in c.commercial.KINDS:self.assertEqual(sum(x.args[1]==kind for x in decode.call_args_list),1,kind)

    def test_projection_status_and_cut_digests_remain_separate(self):
        f=bundle();digests=[f['se']['requested']['digest'],f['sc']['status_source']['payload_digest'],f['sc']['issuer_source']['payload_digest'],c.digest(f['straw'])]
        self.assertEqual(len(set(digests)),4)
        self.assertNotEqual(f['se']['requested']['digest'],f['se']['authorization']['digest'])

    def test_canonical_nfc_size_and_original_identity_aliases(self):
        f=bundle()
        for field,raw in (('issuer_status_content',f['scraw']),('issuer_status_cut',f['straw']),('issuer_status_expectation',f['seraw'])):
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(f,**{field:b' '+raw})
        for alias in ('*','latest','current',' edge '):
            v=copy.deepcopy(f['sc']);v['status_source']['identity']['revision']=alias
            with self.subTest(alias=alias),self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        v=copy.deepcopy(f['sc']);v['verification_reason']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        with self.assertRaises(c.Rejection):read(f,issuer_status_content=b' '*65537)

    def test_status_reading_reason_does_not_establish_ba_currentness(self):
        f=bundle(status_change=lambda v:v.update(observation_reason='current-looking observation',verification_reason='historical verification'))
        self.assertEqual((read(f).wire_outcome,read(f).reason),('unresolved',c.commercial.STATUS_FINAL))

    def test_status_transport_cannot_enter_original_oad_sources(self):
        f=bundle();v=copy.deepcopy(f['ac']);v['request']['sources']['policy_inputs']=[source('CommercialGrantStatusExpectation','post-Grant')]
        with self.assertRaisesRegex(c.Rejection,'native-transport-source'):c.encode(v,'SpawnAuthorizationContent')
