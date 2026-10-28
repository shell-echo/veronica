"""Synthetic projection candidates; independent expected inputs precede mutations."""
import copy
import unittest
from unittest.mock import patch
from fixtures import c, source, identity
from test_spawn_authorization_content import content_bundle, expected_inventory, read as native_read, seal
from projection_read_fixtures import install as install_projection_reads

CONTENT, CUT, EXPECTATION = c.commercial.CONTENT, c.commercial.CUT, c.commercial.EXPECTATION
GAP = {'gap': 'independent required input unknown'}


def bundle(kind='child', *, projection_change=None):
    lineage = copy.deepcopy(content_bundle(kind)['ac']['request']['lineage'])
    projection = dict(encoding='veronica-commercial-grant-projection-jcs-v1',
        type='ExecutionGrantSnapshot', authority='BP03 Authorization Authority',
        identity=dict(identity('ExecutionGrantSnapshot', 'commercial-projection'), revision='original-rev'),
        lineage=lineage, issuer_source=dict(issuer=copy.deepcopy(lineage['business_application']),
            identity=dict(identity('ExecutionGrant', 'issuer-commercial-grant', 'fixture-BA-namespace'), revision='issuer-rev'),
            payload_digest=c.digest(b'original BA payload, not the projection')),
        observation_reason='fixture-observation', verification_reason='fixture-verification',
        applicability_inputs={k: source('fixture-commercial-'+k, 'original-'+k) for k in
                              ('freshness', 'expiry', 'supersession', 'revocation')})
    if projection_change:projection_change(projection)
    raw = c.encode(projection, CONTENT)
    selected = c.native.content_reference(projection, raw, c)
    cut = dict(encoding=c.commercial.CUT_ENCODING, source=copy.deepcopy(selected), lineage=copy.deepcopy(lineage),
               issuer_source=copy.deepcopy(projection['issuer_source']), position='opaque-original-position')
    cut_raw = c.encode(cut, CUT)
    def original(request, cuts):
        request['sources']['commercial_grant'] = copy.deepcopy(selected)
        cuts.append(dict(source=copy.deepcopy(selected), encoding=c.commercial.CUT_ENCODING, locator=c.digest(cut_raw)))
        cuts.sort(key=lambda x: c.common.canonical_json(x['source']))
    f = content_bundle(kind, original_change=original)
    # Explicit independent selection, never reconstructed after candidate mutation.
    expectation = dict(encoding='veronica-commercial-grant-expectation-jcs-v1',
        grant_request_digest=c.digest(c.encode(f['q'], 'GrantReadQuery')), authorization=copy.deepcopy(f['e']['requested']),
        requested=copy.deepcopy(selected), lineage=copy.deepcopy(lineage), issuer_source=copy.deepcopy(projection['issuer_source']),
        applicability_inputs=copy.deepcopy(projection['applicability_inputs']), original_cut=copy.deepcopy(cut))
    f.update(cg=projection, cgraw=raw, cc=cut, ccraw=cut_raw, ce=expectation, ceraw=c.encode(expectation, EXPECTATION))
    return install_projection_reads(f)


def read(f, **changes):
    args=dict(commercial_grant_content=f['cgraw'], commercial_grant_cut=f['ccraw'], commercial_grant_expectation=f['ceraw'],
              projection_read_queries=f['projection_query_raws'], projection_reads=f['projection_read_raws'],
              projection_read_access_bases=f['projection_access_raws'],
              projection_handling_contents=f['handling_raws'], projection_handling_expectations=f['handling_expectation_raws'],
              projection_read_authorization_contents=f['read_authorization_raws'],
              projection_read_authorization_expectations=f['read_authorization_expectation_raws'],
              projection_authorization_read_queries=f['authorization_read_query_raws'],
              projection_authorization_reads=f['authorization_read_raws'])
    args.update(changes)
    return native_read(f, **args)


def change_oad(f, mutate):
    f=copy.deepcopy(f);mutate(f['ac']);seal(f, f['ac'])
    # A deliberately selected new OAD fixture; commercial expected inputs remain fixed.
    f['e'].update(request_digest=c.digest(c.common.canonical_json(f['ac']['request'])),
                  source_set_digest=c.digest(c.common.canonical_json(expected_inventory(f['ac']['request'],f['ac']['source_cuts']))))
    f['eraw']=c.encode(f['e'],'SpawnAuthorizationExpectation')
    f['ce'].update(authorization=copy.deepcopy(f['e']['requested']), grant_request_digest=c.digest(c.encode(f['q'], 'GrantReadQuery')))
    f['ceraw']=c.encode(f['ce'], EXPECTATION)
    return install_projection_reads(f)


class CommercialGrantTests(unittest.TestCase):
    def test_root_and_deep_matching_candidates_remain_unverified(self):
        for kind in ('child', 'grandchild'):
            f=bundle(kind);out=read(f)
            self.assertEqual((out.wire_outcome,out.reason,out.assurance),('unresolved','issuer-status-read-authorization-required-input-gap','unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs,c.UNPROVEN)
            for key in ('authenticated','authorized','usable'):self.assertNotIn(key,out.__dict__)
            self.assertNotEqual(f['cg']['issuer_source']['payload_digest'],f['ce']['requested']['digest'])
            self.assertNotEqual(c.digest(f['ccraw']),f['ce']['requested']['digest'])

    def test_closed_required_content_cut_and_expectation(self):
        f=bundle()
        for kind,value in ((CONTENT,f['cg']),(CUT,f['cc']),(EXPECTATION,f['ce'])):
            for name in (*value,'head','key','authenticated','authorized','current'):
                v=copy.deepcopy(value)
                if name in v:del v[name]
                else:v[name]='forbidden'
                with self.subTest(kind=kind,field=name),self.assertRaises(c.Rejection):c.encode(v,kind)

    def test_source_and_applicability_are_closed_required(self):
        f=bundle()
        for part in ('issuer_source','applicability_inputs'):
            for name in (*f['cg'][part],'implicit'):
                v=copy.deepcopy(f['cg'])
                if name in v[part]:del v[part][name]
                else:v[part][name]='extra'
                with self.subTest(part=part,name=name),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_native_header_projection_owner_and_revision(self):
        f=bundle()
        for field in ('encoding','type','authority','space','revision'):
            v=copy.deepcopy(f['cg'])
            if field=='space':v['identity']['space']='ExecutionGrant'
            elif field=='revision':del v['identity']['revision']
            else:v[field]='wrong'
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(f,commercial_grant_content=c.common.canonical_json(v))

    def test_ba_original_source_is_not_bp03_projection(self):
        f=bundle()
        for field in ('space','issuer','revision'):
            v=copy.deepcopy(f['cg'])
            if field=='space':v['issuer_source']['identity']['space']='ExecutionGrantSnapshot'
            elif field=='issuer':v['issuer_source']['issuer']['local_identity']='other-BA'
            else:del v['issuer_source']['identity']['revision']
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_each_lineage_field_is_bound_to_oad(self):
        for name in bundle()['cg']['lineage']:
            f=bundle();v=copy.deepcopy(f['cg']);v['lineage'][name]['local_identity']='another-'+name
            if name=='business_application':v['issuer_source']['issuer']=copy.deepcopy(v['lineage'][name])
            # Independent OAD still selects original exact projection bytes.
            with self.subTest(name=name),self.assertRaises(c.Rejection):read(f,commercial_grant_content=c.encode(v,CONTENT))

    def test_rehashing_projection_never_replaces_independent_selection(self):
        f=bundle();v=copy.deepcopy(f['cg']);v['verification_reason']='changed'
        raw=c.encode(v,CONTENT);self.assertNotEqual(c.digest(raw),f['ce']['requested']['digest'])
        with self.assertRaisesRegex(c.Rejection,'content-reference-binding'):read(f,commercial_grant_content=raw)

    def test_all_independent_original_issuer_fields_are_checked(self):
        for name in ('issuer','identity','payload_digest'):
            f=bundle();e=copy.deepcopy(f['ce'])
            if name=='issuer':
                e['issuer_source']['issuer']['local_identity']='other';e['lineage']['business_application']=copy.deepcopy(e['issuer_source']['issuer'])
                e['original_cut']=copy.deepcopy(GAP)
            elif name=='identity':e['issuer_source']['identity']['revision']='different';e['original_cut']=copy.deepcopy(GAP)
            else:e['issuer_source']['payload_digest']=c.digest(b'wrong issuer payload');e['original_cut']=copy.deepcopy(GAP)
            with self.subTest(name=name),self.assertRaises(c.Rejection):read(f,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_expectation_query_metadata_precedes_native_and_read_guards(self):
        f=bundle();e=copy.deepcopy(f['ce']);e['grant_request_digest']=c.digest(b'another request');raw=c.encode(e,EXPECTATION)
        for args in ({'spawn_authorization_content':None},{'spawn_authorization_read':None}):
            with self.assertRaisesRegex(c.Rejection,'expectation-query-binding'):read(f,commercial_grant_expectation=raw,**args)

    def test_expectation_oad_and_projection_selection(self):
        for field in ('authorization','requested'):
            f=bundle();e=copy.deepcopy(f['ce']);e[field]['digest']=c.digest(b'wrong independent source')
            if field=='requested':e['original_cut']=copy.deepcopy(GAP)
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(f,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_expectation_source_conflict_not_hidden_by_native_required_gap(self):
        f=bundle();f=change_oad(f,lambda v:v['request']['sources'].update(policy_inputs=copy.deepcopy(GAP)))
        # Rebind only the original OAD caller expectation for the changed fixture.
        f['e']['request_digest']=c.digest(c.common.canonical_json(f['ac']['request']));f['eraw']=c.encode(f['e'],'SpawnAuthorizationExpectation')
        e=copy.deepcopy(f['ce']);e['requested']['digest']=c.digest(b'wrong selected commercial');e['original_cut']=copy.deepcopy(GAP)
        with self.assertRaisesRegex(c.Rejection,'expectation-source-binding'):read(f,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_missing_carriers_are_not_synthesized(self):
        f=bundle()
        for field,reason in (('commercial_grant_content','missing-commercial-grant-content'),('commercial_grant_cut','missing-commercial-grant-original-cut'),('commercial_grant_expectation','missing-commercial-grant-expectation')):
            self.assertEqual(read(f,**{field:None}).reason,reason)

    def test_known_content_conflict_precedes_missing_expectation_and_cut(self):
        f=bundle();v=copy.deepcopy(f['cg']);v['observation_reason']='changed'
        for field in ('commercial_grant_expectation','commercial_grant_cut'):
            with self.assertRaisesRegex(c.Rejection,'content-reference-binding'):read(f,commercial_grant_content=c.encode(v,CONTENT),**{field:None})

    def test_known_cut_conflict_precedes_missing_body_or_expectation(self):
        f=bundle();v=copy.deepcopy(f['cc']);v['position']='different-position';raw=c.encode(v,CUT)
        for field in ('commercial_grant_content','commercial_grant_expectation'):
            with self.assertRaisesRegex(c.Rejection,'original-cut-binding'):read(f,commercial_grant_cut=raw,**{field:None})

    def test_original_cut_digest_and_selected_codec_are_bound(self):
        for field,value in (('encoding','fixture-other-encoding'),('locator',c.digest(b'wrong cut'))):
            f=bundle()
            def mutate(v):
                next(x for x in v['source_cuts'] if x['source']==f['ce']['requested'])[field]=value
            f=change_oad(f,mutate)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'original-cut-binding'):read(f)

    def test_original_cut_missing_and_null_remain_gap(self):
        for mode in ('missing','null'):
            f=bundle()
            def mutate(v):
                if mode=='missing':v['source_cuts']=[x for x in v['source_cuts'] if x['source']!=f['ce']['requested']]
                else:next(x for x in v['source_cuts'] if x['source']==f['ce']['requested']).update(encoding=None,locator=None)
            f=change_oad(f,mutate)
            self.assertEqual(read(f).reason,'commercial-grant-required-input-gap' if mode=='missing' else 'spawn-authorization-native-required-input-gap')

    def test_read_cut_does_not_replace_original_cut(self):
        f=bundle();bad=c.common.canonical_json(f['ar']['cut'])
        with self.assertRaises(c.Rejection):read(f,commercial_grant_cut=bad)

    def test_cut_source_owner_version_and_scope(self):
        f=bundle()
        for field in ('source','authority','revision','lineage','issuer_source'):
            v=copy.deepcopy(f['cc'])
            if field=='source':v['source']['digest']=c.digest(b'other projection')
            elif field=='authority':v['source']['authority']='BusinessApplication'
            elif field=='revision':del v['source']['identity']['revision']
            elif field=='lineage':v['lineage']['tenant']['local_identity']='other'
            else:v['issuer_source']['payload_digest']=c.digest(b'other original source')
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(f,commercial_grant_cut=c.common.canonical_json(v))

    def test_expectation_cut_internal_consistency(self):
        f=bundle()
        for field in ('source','lineage','issuer_source'):
            e=copy.deepcopy(f['ce']);v=e['original_cut']
            if field=='source':v[field]['digest']=c.digest(b'other ref')
            elif field=='lineage':v[field]['tenant']['local_identity']='other'
            else:v[field]['payload_digest']=c.digest(b'other source')
            with self.subTest(field=field),self.assertRaises(c.Rejection):c.encode(e,EXPECTATION)

    def test_each_independent_applicability_ref_is_checked(self):
        for role in bundle()['ce']['applicability_inputs']:
            f=bundle();e=copy.deepcopy(f['ce']);e['applicability_inputs'][role]['digest']=c.digest(b'wrong independent input')
            with self.subTest(role=role),self.assertRaisesRegex(c.Rejection,'commercial-applicability-binding'):read(f,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_gap_in_one_applicability_dimension_cannot_hide_another_conflict(self):
        f=bundle();e=copy.deepcopy(f['ce']);e['applicability_inputs']['freshness']=copy.deepcopy(GAP)
        e['applicability_inputs']['revocation']['digest']=c.digest(b'known conflict')
        with self.assertRaisesRegex(c.Rejection,'commercial-applicability-binding'):read(f,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_original_cut_expectation_gap_cannot_hide_known_source_conflict(self):
        f=bundle();e=copy.deepcopy(f['ce']);e['original_cut']=copy.deepcopy(GAP);e['issuer_source']['payload_digest']=c.digest(b'wrong known source')
        with self.assertRaisesRegex(c.Rejection,'source-expectation-binding'):read(f,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_missing_body_and_expected_cut_gap_cannot_hide_known_cut_source_conflict(self):
        for field in ('identity','payload_digest'):
            f=bundle();cut=copy.deepcopy(f['cc'])
            if field=='identity':cut['issuer_source']['identity']['revision']='other-known-revision'
            else:cut['issuer_source']['payload_digest']=c.digest(b'other-known-payload')
            raw=c.encode(cut,CUT)
            f=change_oad(f,lambda v:next(x for x in v['source_cuts'] if x['source']==cut['source']).update(locator=c.digest(raw)))
            e=copy.deepcopy(f['ce']);e['original_cut']=copy.deepcopy(GAP)
            with self.subTest(field=field),self.assertRaisesRegex(c.Rejection,'cut-source-expectation-binding'):
                read(f,commercial_grant_content=None,commercial_grant_cut=raw,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_known_applicability_and_cut_gaps_never_authorize(self):
        for field in (*bundle()['ce']['applicability_inputs'],'original_cut'):
            f=bundle();e=copy.deepcopy(f['ce'])
            if field=='original_cut':e[field]=copy.deepcopy(GAP)
            else:e['applicability_inputs'][field]=copy.deepcopy(GAP)
            self.assertEqual(read(f,commercial_grant_expectation=c.encode(e,EXPECTATION)).reason,'commercial-grant-required-input-gap')

    def test_body_gap_cannot_hide_independent_known_conflict_in_another_dimension(self):
        f=bundle(projection_change=lambda v:v['applicability_inputs'].update(freshness=copy.deepcopy(GAP)))
        e=copy.deepcopy(f['ce']);e['applicability_inputs']['revocation']['digest']=c.digest(b'another known source')
        with self.assertRaisesRegex(c.Rejection,'commercial-applicability-binding'):read(f,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_body_applicability_gaps_are_not_filled_by_expectation(self):
        for role in ('freshness','expiry','supersession','revocation'):
            f=bundle(projection_change=lambda v:v['applicability_inputs'].update({role:copy.deepcopy(GAP)}))
            e=copy.deepcopy(f['ce']);e['applicability_inputs'][role]=source('fixture-commercial-'+role,'known-independent-'+role)
            with self.subTest(role=role):self.assertEqual(read(f,commercial_grant_expectation=c.encode(e,EXPECTATION)).reason,'commercial-grant-required-input-gap')

    def test_unversioned_unselected_applicability_stays_unknown(self):
        f=bundle(projection_change=lambda v:v['applicability_inputs']['freshness']['identity'].pop('revision'))
        self.assertEqual(read(f).reason,'commercial-grant-required-input-gap')

    def test_cross_oad_source_fork_is_checked_before_missing_cut(self):
        f=bundle(projection_change=lambda v:v['applicability_inputs'].update(freshness=copy.deepcopy(GAP)))
        e=copy.deepcopy(f['ce']);ref=copy.deepcopy(f['ac']['request']['sources']['policy_inputs'][0]);ref['digest']=c.digest(b'forked known OAD source')
        e['applicability_inputs']['freshness']=ref
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):read(f,commercial_grant_cut=None,commercial_grant_expectation=c.encode(e,EXPECTATION))

    def test_self_history_and_future_transport_dependencies_reject(self):
        f=bundle()
        for ref in (f['ce']['requested'],f['ce']['authorization'],f['q']['requested']['grant'],
                    source('AgentRun','planned-child','BP01 Execution Authority'),
                    source('CommercialGrantExpectation','post-Grant'),source('GrantReadCandidate','transport')):
            v=copy.deepcopy(f['cg']);v['applicability_inputs']['expiry']=copy.deepcopy(ref)
            with self.subTest(kind=ref['type']),self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        v=copy.deepcopy(f['cg']);ref=copy.deepcopy(f['ce']['requested']);ref['identity']['revision']='older'
        v['applicability_inputs']['expiry']=ref
        with self.assertRaisesRegex(c.Rejection,'self-source'):c.encode(v,CONTENT)

    def test_same_version_fork_across_applicability_sources_rejects(self):
        f=bundle();v=copy.deepcopy(f['cg']);v['applicability_inputs']['expiry']=copy.deepcopy(v['applicability_inputs']['freshness'])
        v['applicability_inputs']['expiry']['digest']=c.digest(b'fork')
        with self.assertRaisesRegex(c.Rejection,'content-source-conflict'):c.encode(v,CONTENT)

    def test_known_projection_status_dependency_retains_bp03_owner(self):
        f=bundle();v=copy.deepcopy(f['cg']);v['applicability_inputs']['revocation']=source('ExecutionGrantStatusSnapshot','status','Provider')
        with self.assertRaisesRegex(c.Rejection,'known-source-owner'):c.encode(v,CONTENT)

    def test_all_new_carriers_decode_once(self):
        f=bundle('grandchild')
        with patch.object(c,'decode',wraps=c.decode) as decode:self.assertEqual(read(f).reason,'issuer-status-read-authorization-required-input-gap')
        for kind in (CONTENT,CUT,EXPECTATION,'SpawnAuthorizationContent'):
            self.assertEqual(sum(x.args[1]==kind for x in decode.call_args_list),1,kind)

    def test_original_oad_read_negative_and_unknown_do_not_parse_new_payloads(self):
        f=bundle()
        for mode in ('missing','denied','unknown','noncurrent'):
            ar=copy.deepcopy(f['ar']);args={}
            if mode=='missing':args['spawn_authorization_read']=None
            elif mode in ('denied','unknown'):
                ar.update(read_access=mode,currentness='unknown',cut=None);args['spawn_authorization_read']=c.encode(ar,'SpawnAuthorizationReadCandidate')
            else:
                ar['currentness']='reported_noncurrent';args['spawn_authorization_read']=c.encode(ar,'SpawnAuthorizationReadCandidate')
            with patch.object(c,'decode',wraps=c.decode) as decode:
                read(f,commercial_grant_content=b'not-json',commercial_grant_cut=b'not-json',**args)
            self.assertFalse(any(x.args[1] in (CONTENT,CUT) for x in decode.call_args_list),mode)

    def test_original_native_negative_or_required_gap_does_not_parse_new_payloads(self):
        for mode in ('denied','unresolved','missing','gap'):
            f=bundle();args={}
            if mode=='missing':args['spawn_authorization_content']=None
            elif mode=='gap':
                f=change_oad(f,lambda v:v['request']['sources'].update(policy_inputs=copy.deepcopy(GAP)))
                f['e']['request_digest']=c.digest(c.common.canonical_json(f['ac']['request']));f['eraw']=c.encode(f['e'],'SpawnAuthorizationExpectation')
            else:f=change_oad(f,lambda v:v.update(outcome=mode))
            with patch.object(c,'decode',wraps=c.decode) as decode:
                read(f,commercial_grant_content=b'not-json',commercial_grant_cut=b'not-json',**args)
            self.assertFalse(any(x.args[1] in (CONTENT,CUT) for x in decode.call_args_list),mode)

    def test_wire_noncanonical_unicode_and_size_reject(self):
        f=bundle()
        for field,raw in (('commercial_grant_content',f['cgraw']),('commercial_grant_cut',f['ccraw']),('commercial_grant_expectation',f['ceraw'])):
            with self.subTest(field=field),self.assertRaises(c.Rejection):read(f,**{field:b' '+raw})
        v=copy.deepcopy(f['cg']);v['verification_reason']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(v,CONTENT)
        with self.assertRaises(c.Rejection):read(f,commercial_grant_content=b' '*65537)

    def test_issuer_source_identifiers_reject_implicit_aliases(self):
        f=bundle()
        for alias in ('*','latest','current',' edge '):
            v=copy.deepcopy(f['cg']);v['issuer_source']['identity']['revision']=alias
            with self.subTest(alias=alias),self.assertRaises(c.Rejection):c.encode(v,CONTENT)

    def test_new_wrapper_cannot_become_original_oad_dependency(self):
        f=bundle();v=copy.deepcopy(f['ac']);v['request']['sources']['policy_inputs']=[source('CommercialGrantExpectation','post-Grant')]
        with self.assertRaisesRegex(c.Rejection,'native-transport-source'):c.encode(v,'SpawnAuthorizationContent')
