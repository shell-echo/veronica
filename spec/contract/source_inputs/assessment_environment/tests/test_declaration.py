"""Canonical declaration candidates and direct declared closure; not source proof."""
import copy
import unittest
import contract as c
from test_contract import identity,ref,declaration,fixtures,reply,assess,CLAIM_NAMES

def complete_candidate():
    """All carrier fields populated; role/owner truth is still deliberately unproved."""
    d=declaration();sources=copy.deepcopy(d['claims']['platform']['sources'])
    for name,claim in d['claims'].items():
        if 'gap' not in claim:continue
        if name in ('topology','failure_domains'):
            d['claims'][name]=dict(description='synthetic declaration, not a physical observation',sources=copy.deepcopy(sources))
        elif name=='operational_owner':
            d['claims'][name]=dict(identities=[identity('Principal','fixture-operator')],sources=copy.deepcopy(sources))
        elif name=='validity':
            d['claims'][name]=dict(not_before='2026-01-01T00:00:00Z',not_after='2027-01-01T00:00:00Z',sources=copy.deepcopy(sources))
        else:d['claims'][name]=dict(references=copy.deepcopy(sources))
    return d

def bind(d,phase='restricted_test_admission'):
    q,_,_=fixtures(phase);raw=c.encode(d,'Declaration')
    q.update(environment=c.declaration_ref(raw),scope=copy.deepcopy(d['scope']),purpose=d['purpose'])
    q['required_sources']=c.declared_sources(raw)
    if 'admission' in q:q['admission']['environment']=copy.deepcopy(q['environment'])
    return q,reply(q)

def with_observation():
    d=complete_candidate();obs=ref('fixture.append-observation','fixture-original-observer','observation')
    del obs['identity']['revision']
    d['claims']['topology']['sources'].append(copy.deepcopy(obs))
    d['claims']['topology']['sources'].sort(key=c.common.canonical_json)
    d['source_cuts'].append(dict(source=copy.deepcopy(obs),cuts=[dict(encoding=None,locator=None)]))
    d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
    return d,obs

class DeclarationTests(unittest.TestCase):
    def test_complete_closed_carrier_has_19_groups_and_ref_matches_its_own_bytes(self):
        d=complete_candidate();raw=c.encode(d,'Declaration');r=c.declaration_ref(raw)
        self.assertEqual(set(d['claims']),set(CLAIM_NAMES));self.assertEqual(len(d['claims']),19)
        self.assertEqual(r['digest'],c.digest(raw));self.assertEqual(r['type'],'EnvironmentRevision')
        self.assertNotIn('digest',d);self.assertNotIn('current_head',d)
        self.assertEqual(c.declared_sources(raw),d['claims']['platform']['sources'])

    def test_every_required_group_is_closed_and_gap_is_not_an_omission_default(self):
        for name in CLAIM_NAMES:
            with self.subTest(name=name):
                d=complete_candidate();del d['claims'][name]
                with self.assertRaises(c.Rejection):c.encode(d,'Declaration')
                d=complete_candidate();d['claims'][name]={'gap':'not obtained'}
                q,r=bind(d);self.assertEqual(assess(q,r,d).reason,'declared-environment-gap')

    def test_field_and_cut_changes_rebind_the_declaration_digest(self):
        base=complete_candidate();original=c.declaration_ref(c.encode(base,'Declaration'))
        for name in CLAIM_NAMES:
            with self.subTest(name=name):
                d=copy.deepcopy(base);d['claims'][name]={'gap':'changed original field'}
                self.assertNotEqual(c.declaration_ref(c.encode(d,'Declaration'))['digest'],original['digest'])
        d=copy.deepcopy(base);d['source_cuts'][0]['cuts'][0]['locator']='changed'
        self.assertNotEqual(c.declaration_ref(c.encode(d,'Declaration'))['digest'],original['digest'])

    def test_edited_declaration_cannot_match_old_selected_environment_ref(self):
        q,r,d=fixtures();d['purpose']='changed original purpose'
        self.assertEqual(assess(q,r,d).reason,'declaration-reference-binding')

    def test_scope_and_purpose_match_independent_of_same_ref_bytes(self):
        for field in ('purpose','scope'):
            q,r,d=fixtures()
            if field=='purpose':q[field]='foreign-purpose'
            else:q[field]['principal']['local_identity']='foreign'
            self.assertEqual(assess(q,reply(q),d).reason,'declaration-'+field+'-binding')

    def test_missing_declaration_has_no_legacy_conditional_match_path(self):
        q,r,_=fixtures();out=c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'))
        self.assertEqual(out.wire_outcome,'unresolved');self.assertEqual(out.reason,'missing-environment-declaration')

    def test_wrong_kind_owner_extra_future_result_and_git_identity_rejected(self):
        for change in ('kind','owner','self_digest','future_result','git_commit','raw_credential'):
            with self.subTest(change=change):
                d=complete_candidate()
                if change=='kind':d['type']='DeploymentRevision'
                elif change=='owner':d['authority']='collector'
                else:d[change]='forged'
                with self.assertRaises(c.Rejection):c.encode(d,'Declaration')

    def test_declaration_must_be_canonical_before_hashing(self):
        raw=c.encode(complete_candidate(),'Declaration')
        for variant in (b' '+raw,b'\xef\xbb\xbf'+raw,raw+b'\n',raw[:-1]+b',"type":"EnvironmentRevision"}'):
            with self.assertRaises(c.Rejection):c.declaration_ref(variant)

    def test_sources_derive_from_reference_values_as_well_as_support_bases(self):
        d=complete_candidate();extra=ref('ApplicationBaselineRevision','Application baseline authority','extra')
        d['claims']['configuration']={'references':[extra]}
        with self.assertRaisesRegex(c.Rejection,'declaration-source-cut-closure'):c.encode(d,'Declaration')
        d['source_cuts'].append(dict(source=extra,cuts=[dict(encoding=None,locator=None)]))
        d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
        self.assertIn(extra,c.declared_sources(c.encode(d,'Declaration')))

    def test_missing_extra_duplicate_and_reordered_source_cut_entries_rejected(self):
        for fault in ('missing','extra','duplicate','order'):
            with self.subTest(fault=fault):
                d=complete_candidate()
                if fault=='missing':d['source_cuts'].pop()
                elif fault=='extra':d['source_cuts'].append(dict(source=ref('ContractRevision','Contract revision authority','unreferenced'),cuts=[dict(encoding=None,locator=None)]))
                elif fault=='duplicate':d['source_cuts'].append(copy.deepcopy(d['source_cuts'][0]))
                else:d['source_cuts'].reverse()
                if fault!='order':d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
                with self.assertRaises(c.Rejection):c.encode(d,'Declaration')

    def test_same_version_conflicting_digest_or_authority_across_claims_rejected(self):
        for field in ('digest','authority'):
            d=complete_candidate();d['claims']['toolchain']['sources'][0][field]='sha256:'+'b'*64 if field=='digest' else 'foreign-owner'
            d['claims']['toolchain']['sources'].sort(key=c.common.canonical_json)
            reason='declaration-source-reference-conflict' if field=='digest' else 'closed-shape'
            with self.assertRaisesRegex(c.Rejection,reason):c.encode(d,'Declaration')

    def test_shared_exact_refs_are_not_duplicated_in_root_closure(self):
        d=complete_candidate();self.assertEqual(len(c.declared_sources(c.encode(d,'Declaration'))),2)
        d['claims']['platform']['sources'].append(copy.deepcopy(d['claims']['platform']['sources'][0]))
        d['claims']['platform']['sources'].sort(key=c.common.canonical_json)
        with self.assertRaises(c.Rejection):c.encode(d,'Declaration')

    def test_multiple_cuts_are_preserved_without_repair_or_dedup(self):
        d=complete_candidate();cuts=[dict(encoding='unselected-a',locator='one'),dict(encoding='unselected-b',locator='two')]
        cuts.sort(key=c.common.canonical_json);d['source_cuts'][0]['cuts']=cuts
        self.assertEqual(c.decode(c.encode(d,'Declaration'),'Declaration')['source_cuts'][0]['cuts'],cuts)
        for bad in (list(reversed(cuts)),[cuts[0],cuts[0]]):
            d['source_cuts'][0]['cuts']=bad
            with self.assertRaises(c.Rejection):c.encode(d,'Declaration')

    def test_unsupported_native_source_is_preserved_not_filtered_to_five_classes(self):
        d=complete_candidate();native=ref('DataHandlingDecision','Data Handling Authority','native')
        d['claims']['data_policy']={'references':[native]}
        d['source_cuts'].append(dict(source=native,cuts=[dict(encoding=None,locator=None)]))
        d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
        self.assertIn(native,c.declared_sources(c.encode(d,'Declaration')))
        q,r=bind(d);out=assess(q,r,d)
        self.assertEqual(out.reason,'unsupported-declared-source');self.assertEqual(out.wire_outcome,'unresolved')

    def test_unknown_declared_source_missing_from_query_or_read_is_blocked_first(self):
        d,obs=with_observation();q,r=bind(d)
        q['required_sources']=[x for x in q['required_sources'] if x!=obs]
        self.assertEqual(assess(q,reply(q),d).reason,'query-declared-source-set-mismatch')
        q,r=bind(d);r['source_reports']=[x for x in r['source_reports'] if x['source']!=obs]
        self.assertEqual(assess(q,r,d).reason,'declared-source-set-mismatch')

    def test_append_observation_round_trips_without_fabricated_revision(self):
        d,obs=with_observation();raw=c.encode(d,'Declaration');q,r=bind(d)
        self.assertIn(obs,c.declared_sources(raw));self.assertIn(obs,q['required_sources'])
        self.assertIn(obs,[x['source'] for x in r['source_reports']]);self.assertNotIn('revision',obs['identity'])
        self.assertEqual(assess(q,r,d).reason,'unsupported-declared-source')
        self.assertNotIn('revision',c.decode(raw,'Declaration')['claims']['topology']['sources'][-1]['identity'])

    def test_append_observation_conflicting_digest_or_writer_is_not_a_second_source(self):
        for field in ('digest','authority'):
            d,obs=with_observation();other=copy.deepcopy(obs)
            other[field]='sha256:'+'b'*64 if field=='digest' else 'another-writer'
            d['claims']['failure_domains']['sources'].append(other)
            d['claims']['failure_domains']['sources'].sort(key=c.common.canonical_json)
            with self.assertRaisesRegex(c.Rejection,'declaration-source-reference-conflict'):c.encode(d,'Declaration')

    def test_environment_and_admission_version_fields_are_still_required(self):
        for location in ('environment','admission'):
            q,_,_=fixtures('restricted_test_execution')
            target=q['environment'] if location=='environment' else q['admission']['reference']
            del target['identity']['revision']
            with self.assertRaises(c.Rejection):c.encode(q,'Query')

    def test_seventeen_supported_sources_fit_declaration_query_and_read(self):
        sources=[ref('ContractRevision','Contract revision authority','source-'+str(i).zfill(2)) for i in range(17)]
        q,r,d=fixtures(sources=sources)
        self.assertEqual(len(c.declared_sources(c.encode(d,'Declaration'))),17)
        self.assertEqual(len(c.decode(c.encode(q,'Query'),'Query')['required_sources']),17)
        self.assertEqual(len(c.decode(c.encode(r,'ReadCandidate'),'ReadCandidate')['source_reports']),17)
        self.assertEqual(assess(q,r,d).reason,'declared-environment-gap')

    def test_all_three_carriers_share_the_64_source_boundary(self):
        sources=[ref('ContractRevision','Contract revision authority','source-'+str(i).zfill(2)) for i in range(64)]
        sources.sort(key=c.common.canonical_json);d=declaration([sources[0]])
        d['claims']['platform']['sources']=copy.deepcopy(sources[:32])
        d['claims']['configuration']={'references':copy.deepcopy(sources[32:])}
        d['source_cuts']=[dict(source=copy.deepcopy(x),cuts=[dict(encoding=None,locator=None)]) for x in sources]
        q,r=bind(d)
        self.assertEqual(len(q['required_sources']),64);self.assertEqual(len(r['source_reports']),64)
        self.assertEqual(assess(q,r,d).reason,'declared-environment-gap')
        extra=ref('ContractRevision','Contract revision authority','source-64')
        q['required_sources'].append(extra);q['required_sources'].sort(key=c.common.canonical_json)
        with self.assertRaises(c.Rejection):c.encode(q,'Query')
        r['source_reports'].append(dict(source=extra,status='reported_usable',cut_token='candidate'))
        r['source_reports'].sort(key=lambda x:c.common.canonical_json(x['source']))
        with self.assertRaises(c.Rejection):c.encode(r,'ReadCandidate')
        d['claims']['topology']={'description':'synthetic','sources':[extra]}
        d['source_cuts'].append(dict(source=extra,cuts=[dict(encoding=None,locator=None)]))
        d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
        with self.assertRaises(c.Rejection):c.encode(d,'Declaration')

    def test_claimed_cut_codec_or_locator_never_self_selects_a_verifier(self):
        for missing in (True,False):
            d=complete_candidate()
            for entry in d['source_cuts']:
                entry['cuts']=[dict(encoding=None if missing else 'self-declared-codec',locator=None if missing else 'self-signed-proof')]
            q,r=bind(d);out=assess(q,r,d)
            self.assertEqual(out.wire_outcome,'unresolved')
            self.assertEqual(out.reason,'typed-source-cut-unresolved' if missing else 'typed-source-cut-unsupported')
            self.assertEqual(out.assurance,'unverified_source_candidate')

    def test_changed_read_cut_is_not_blindly_equated_to_original_immutable_cut(self):
        d=complete_candidate();q,r=bind(d);r['source_reports'][0]['cut_token']='fresh-owner-read-different-from-original'
        self.assertEqual(assess(q,r,d).reason,'typed-source-cut-unresolved')

    def test_static_validity_is_syntax_and_order_not_current_time_or_permission(self):
        for start,end in [('2026-02-30T00:00:00Z','2027-01-01T00:00:00Z'),('2027-01-01T00:00:00Z','2026-01-01T00:00:00Z')]:
            d=complete_candidate();d['claims']['validity'].update(not_before=start,not_after=end)
            with self.assertRaises(c.Rejection):c.encode(d,'Declaration')
        d=complete_candidate();d['claims']['validity'].update(not_before='2020-01-01T00:00:00Z',not_after='2021-01-01T00:00:00Z')
        q,r=bind(d);self.assertEqual(assess(q,r,d).wire_outcome,'unresolved')

    def test_wrong_source_space_or_raw_untyped_cut_fields_rejected(self):
        d=complete_candidate();d['claims']['platform']['sources'][0]['identity']['space']='wrong'
        with self.assertRaises(c.Rejection):c.encode(d,'Declaration')
        d=complete_candidate();d['source_cuts'][0]['cuts'][0]['authenticated']='yes'
        with self.assertRaises(c.Rejection):c.encode(d,'Declaration')

    def test_both_query_and_reply_omit_declared_source_is_blocked(self):
        q,r,d=fixtures();q['required_sources']=q['required_sources'][:1]
        out=assess(q,reply(q),d);self.assertEqual(out.reason,'query-declared-source-set-mismatch')
        self.assertEqual(out.assurance,'unverified_source_candidate')

    def test_empty_known_set_needs_no_fabricated_source_but_never_waives_requirements(self):
        q,_,_=fixtures();d=complete_candidate()
        d['claims']={name:{'gap':'not obtained'} for name in CLAIM_NAMES};d['source_cuts']=[]
        raw=c.encode(d,'Declaration');q['environment']=c.declaration_ref(raw);q['required_sources']=[]
        out=assess(q,reply(q),d);self.assertEqual(out.reason,'declared-environment-gap')
        self.assertEqual(out.wire_outcome,'unresolved')
        q,_,d=fixtures();q['required_sources']=[]
        self.assertEqual(assess(q,reply(q),d).reason,'query-declared-source-set-mismatch')

    def test_all_known_source_profiles_keep_exact_owner_and_revision_in_all_carriers(self):
        owners={'ContractRevision':'Contract revision authority','ApplicationDependencyLockRevision':'Application dependency-lock authority','ApplicationBaselineRevision':'Application baseline authority','PlatformIntegrationRevision':'Application integration authority','DeploymentRevision':'Deployment configuration authority'}
        def corrupt(value,kind,fault):
            if type(value) is dict:
                if set(value)=={'type','authority','identity','digest'} and value['type']==kind:
                    if fault=='revision':del value['identity']['revision']
                    else:value['authority']='different-owner'
                else:
                    for child in value.values():corrupt(child,kind,fault)
            elif type(value) is list:
                for child in value:corrupt(child,kind,fault)
        for kind,owner in owners.items():
            for fault in ('revision','owner'):
                for carrier in ('Declaration','Query','ReadCandidate'):
                    with self.subTest(kind=kind,fault=fault,carrier=carrier):
                        q,r,d=fixtures(sources=[ref(kind,owner,kind)])
                        value={'Declaration':d,'Query':q,'ReadCandidate':r}[carrier]
                        corrupt(value,kind,fault)
                        with self.assertRaises(c.Rejection):c.encode(value,carrier)

if __name__=='__main__':unittest.main()
