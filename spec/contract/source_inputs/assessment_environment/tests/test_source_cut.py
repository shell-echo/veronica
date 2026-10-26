"""Synthetic native Contract content; never issued Contract or true closure proof."""
import copy
import unittest
from unittest.mock import patch
import contract as c
from test_contract import identity,reply,ref
from test_declaration import complete_candidate,bind

def source():
    schema={'$schema':c.common.DIALECT,'$id':'urn:veronica:source-member:a-schema',
            '$defs':{'text':{'type':'string'}},'type':'object',
            'properties':{'value':{'$ref':'#/$defs/text'}}}
    members=[dict(key=schema['$id'],role='schema',content=c.common.canonical_json(schema).decode()),
             dict(key='urn:veronica:source-member:b-fixture',role='fixture',content='{"value":"synthetic"}'),
             dict(key='urn:veronica:source-member:c-conformance',role='conformance',content='{"required_case":"unexecuted"}')]
    return dict(encoding=c.CONTRACT_CONTENT,type='ContractRevision',authority='Contract revision authority',
                identity=identity('ContractRevision','synthetic-contract','1'),blueprint=c.launcher.accepted_inputs(),
                members=members,compatibility_versions=['unissued-private-v1'],encoding_versions=['fixture-jcs-v1'])

def environment(s):
    raw=c.encode(s,'ContractSource');ref=c.contract_source_ref(raw);d=complete_candidate()
    for claim in d['claims'].values():
        for key in ('sources','references'):
            if key in claim:claim[key]=[copy.deepcopy(ref)]
    d['source_cuts']=[dict(source=ref,cuts=[dict(encoding=c.CONTRACT_CONTENT,locator=ref['digest'])])]
    q,r=bind(d);return q,r,d,raw

def read_context(q):
    """Explicit synthetic actor/recipient, never inferred production authentication."""
    actor=copy.deepcopy(q['scope']);actor['principal']['local_identity']='fixture-reader'
    destination=copy.deepcopy(q['scope']);destination['principal']['local_identity']='fixture-recipient'
    return c.encode(dict(encoding='veronica-contract-read-context-jcs-v1',action='read_contract_source',
                         actor=dict(kind='tenant_principal',scope=actor),destination=destination,
                         representation='canonical_content'),'ContractReadContext')

def assess(q,r,d,*raw,owner_reads=True):
    from authorization_fixtures import inputs
    from handling_fixtures import source_reads
    ctx=read_context(q)
    return c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),source_contents=raw,read_context_raw=ctx,
                    source_reads=source_reads(q,d,ctx) if owner_reads else (),**inputs(q,d,ctx))

class ContractSourceTests(unittest.TestCase):
    def test_native_typed_bytes_own_ref_and_complete_declared_members(self):
        s=source();raw=c.encode(s,'ContractSource');ref=c.contract_source_ref(raw)
        self.assertEqual(c.decode(raw,'ContractSource'),s);self.assertEqual(ref['digest'],c.digest(raw))
        self.assertEqual(len(s['blueprint']['decisions']),60)
        self.assertNotIn('digest',s);self.assertNotIn('current',s)

    def test_wrong_branch_owner_identity_extra_gate_and_generic_dictionary_reject(self):
        for fault in ('type','authority','identity','gate','digest','dict'):
            with self.subTest(fault=fault):
                s=source()
                if fault=='identity':del s['identity']['revision']
                elif fault=='dict':s={'arbitrary':'value'}
                else:s[fault]='forged'
                with self.assertRaises(c.Rejection):c.encode(s,'ContractSource')

    def test_full_content_before_hash_no_noncanonical_wire(self):
        raw=c.encode(source(),'ContractSource')
        for bad in (b' '+raw,raw+b'\n',b'\xef\xbb\xbf'+raw):
            with self.assertRaises(c.Rejection):c.contract_source_ref(bad)

    def test_every_member_and_version_binds_own_digest(self):
        s=source();old=c.contract_source_ref(c.encode(s,'ContractSource'))
        for key in ('members','compatibility_versions','encoding_versions'):
            t=copy.deepcopy(s)
            if key=='members':t[key][-1]['content']='{"required_case":"changed-unexecuted"}'
            else:t[key]=['changed']
            self.assertNotEqual(c.contract_source_ref(c.encode(t,'ContractSource')),old)

    def test_blueprint_and_complete_ordered_adr_set_are_actual_native_inputs(self):
        for fault in ('revision','digest','missing','order','adr_digest'):
            s=source();b=s['blueprint']
            if fault=='missing':b['decisions'].pop()
            elif fault=='order':b['decisions'].reverse()
            elif fault=='adr_digest':b['decisions'][0]['digest']='sha256:'+'0'*64
            else:b[fault]='other' if fault=='revision' else 'sha256:'+'0'*64
            with self.assertRaisesRegex(c.Rejection,'contract-blueprint-binding'):c.encode(s,'ContractSource')

    def test_acceptance_external_trust_not_a_candidate_field_or_cached_read(self):
        s=source()
        with patch.object(c.launcher,'accepted_inputs',side_effect=ValueError('trusted source changed')):
            with self.assertRaises(ValueError):c.encode(s,'ContractSource')
        s['accepted']='true'
        with self.assertRaises(c.Rejection):c.encode(s,'ContractSource')

    def test_native_acceptance_resolver_compares_external_record_trust(self):
        trust=c.launcher.TRUST;binding=c.launcher.binding()
        for position in (1,2,3):
            changed=list(trust);changed[position]='sha256:'+'0'*64 if position==3 else 'different-authority-or-record'
            with patch.object(c.launcher,'TRUST',tuple(changed)),patch.object(c.launcher,'binding',return_value=binding):
                with self.assertRaisesRegex(ValueError,'accepted Blueprint trust'):c.launcher.accepted_inputs()

    def test_member_missing_role_duplicate_or_order_is_not_repaired(self):
        for fault in ('missing','role','duplicate','order'):
            s=source()
            if fault=='missing':s['members'].pop()
            elif fault=='role':s['members'][1]['role']='schema'
            elif fault=='duplicate':s['members'].append(copy.deepcopy(s['members'][-1]))
            else:s['members'].reverse()
            with self.assertRaises(c.Rejection):c.encode(s,'ContractSource')

    def test_all_members_are_canonical_json_not_paths_or_executable_content(self):
        for content in (' {"value":1}','{"value":1,"value":2}','file:///tmp/source','__import__("os")','{"x":NaN}'):
            s=source();s['members'][1]['content']=content
            with self.assertRaises(c.Rejection):c.encode(s,'ContractSource')

    def test_schema_identity_shape_and_local_fragment_are_verified(self):
        for fault in ('dialect','id','type','fragment','fragment_type','fragment_shape','external','dynamic','nested_id','anchor'):
            with self.subTest(fault=fault):
                s=source();m=s['members'][0];schema=c.common.parse_json(m['content'].encode())
                if fault=='dialect':schema['$schema']='https://unknown.invalid/schema'
                elif fault=='id':schema['$id']='urn:veronica:source-member:wrong'
                elif fault=='type':schema['type']='unknown'
                elif fault=='fragment':schema['properties']['value']['$ref']='#/$defs/missing'
                elif fault=='fragment_type':schema['title']='ordinary string';schema['properties']['value']['$ref']='#/title'
                elif fault=='fragment_shape':schema['default']={'type':'bad-schema'};schema['properties']['value']['$ref']='#/default'
                elif fault=='external':schema['properties']['value']['$ref']='https://never.invalid/schema'
                elif fault=='dynamic':schema['$dynamicRef']='#/$defs/text'
                elif fault=='nested_id':schema['$defs']['text']['$id']='urn:nested'
                else:schema['$anchor']='root'
                m['content']=c.common.canonical_json(schema).decode()
                with self.assertRaises(c.Rejection):c.encode(s,'ContractSource')

    def test_version_lists_are_nonempty_ordered_and_unique(self):
        for key in ('compatibility_versions','encoding_versions'):
            for bad in ([],['same','same'],['z','a']):
                s=source();s[key]=bad
                with self.assertRaises(c.Rejection):c.encode(s,'ContractSource')

    def test_environment_uses_real_typed_content_bytes_but_never_authenticates(self):
        q,r,d,raw=environment(source());out=assess(q,r,d,raw,owner_reads=False)
        self.assertEqual(out.reason,'missing-contract-source-read')
        self.assertEqual(out.wire_outcome,'unresolved');self.assertEqual(out.remaining_proofs,c.UNPROVEN)
        self.assertEqual(out.assurance,'unverified_source_candidate')

    def test_matching_locator_without_native_bytes_stays_unresolved(self):
        q,r,d,_=environment(source());self.assertEqual(assess(q,r,d).reason,'missing-contract-source-content')

    def test_old_content_digest_different_source_or_duplicate_cannot_fill_cut(self):
        q,r,d,raw=environment(source());s=source();s['encoding_versions']=['changed']
        with self.assertRaisesRegex(c.Rejection,'contract-source-reference-binding'):assess(q,r,d,c.encode(s,'ContractSource'))
        with self.assertRaisesRegex(c.Rejection,'contract-source-duplicate'):assess(q,r,d,raw,raw)
        s=source();s['identity']['local_identity']='extra'
        with self.assertRaisesRegex(c.Rejection,'contract-source-reference-binding'):assess(q,r,d,raw,c.encode(s,'ContractSource'))

    def test_known_original_cut_locator_cannot_rebind_and_fresh_read_is_separate(self):
        q,r,d,raw=environment(source());d['source_cuts'][0]['cuts'][0]['locator']='wrong-original-cut'
        q,r=bind(d)
        with self.assertRaisesRegex(c.Rejection,'contract-cut-content-binding'):assess(q,r,d,raw)
        q,r,d,raw=environment(source());r['source_reports'][0]['cut_token']='fresh-independent-current-read'
        self.assertEqual(assess(q,r,d,raw,owner_reads=False).reason,'missing-contract-source-read')

    def test_unknown_other_source_does_not_hide_broken_known_content(self):
        q,r,d,raw=environment(source());other=ref('fixture-observation','original-other-observer','unknown')
        del other['identity']['revision']
        d['claims']['topology']['sources'].append(other)
        d['claims']['topology']['sources'].sort(key=c.common.canonical_json)
        d['source_cuts'].append(dict(source=other,cuts=[dict(encoding=None,locator=None)]))
        d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']));q,r=bind(d)
        with self.assertRaises(c.Rejection):assess(q,r,d,b'{}')
        self.assertEqual(assess(q,r,d,raw).reason,'unsupported-declared-source')
        q,r,d,raw=environment(source());d['source_cuts'][0]['cuts'][0]['encoding']='unknown-codec'
        q,r=bind(d)
        with self.assertRaises(c.Rejection):assess(q,r,d,b'{}')
        self.assertEqual(assess(q,r,d,raw).reason,'typed-source-cut-unsupported')

    def test_native_content_cannot_skip_query_read_or_phase_bindings(self):
        q,r,d,raw=environment(source());q['required_sources']=[]
        self.assertEqual(assess(q,reply(q),d,raw).reason,'query-declared-source-set-mismatch')
        q,r,d,raw=environment(source());r['source_reports']=[]
        self.assertEqual(assess(q,r,d,raw).reason,'declared-source-set-mismatch')
        q,r,d,raw=environment(source());r['disposition']='revoked'
        self.assertEqual(assess(q,r,d,raw).reason,'environment-invalidated')

    def test_no_positive_result_from_unexecuted_fixture_and_conformance_members(self):
        q,r,d,raw=environment(source());out=assess(q,r,d,raw)
        self.assertFalse(hasattr(out,'gate_passed'));self.assertFalse(hasattr(out,'authorized'))
        self.assertIn('actual required and transitive', ' '.join(out.remaining_proofs))

if __name__=='__main__':unittest.main()
