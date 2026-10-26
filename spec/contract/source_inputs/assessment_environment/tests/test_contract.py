"""Synthetic wire candidates, including deliberate forgeries; no source service."""
import copy
import dataclasses
import json
import unittest
import contract as c

ENV='BP05 Assessment Environment Authority'
def identity(space,name,revision=None):
    r=dict(space=space,namespace_owner='fixture-namespace',local_identity=name)
    if revision is not None:r['revision']=revision
    return r
def ref(kind,owner,name='one',revision='1',letter='a'):
    return dict(type=kind,authority=owner,identity=identity(kind,name,revision),digest='sha256:'+letter*64)
CLAIM_NAMES=('platform','toolchain','build','dependencies','components','configuration','activation','isolation_policy','network_policy','file_policy','data_policy','resource_limits','resource_classes','clock_interfaces','observation_interfaces','topology','failure_domains','operational_owner','validity')
def declaration(sources=None):
    if sources is None:sources=[ref('ContractRevision','Contract revision authority','contract'),ref('ApplicationDependencyLockRevision','Application dependency-lock authority','lock')]
    sources=sorted(copy.deepcopy(sources),key=c.common.canonical_json)
    scope={k:identity(space,name) for k,space,name in [('business_application','BusinessApplication','business'),('client_application','ClientApplication','client'),('tenant','Tenant','tenant'),('principal','Principal','principal')]}
    claims={name:{'gap':'required original source not obtained by this synthetic fixture'} for name in CLAIM_NAMES}
    for name in ('platform','toolchain','build','dependencies','components'):
        claims[name]=dict(identities=[identity('fixture-'+name,name,'1')],sources=copy.deepcopy(sources))
    d=dict(encoding='veronica-environment-declaration-jcs-v1',type='EnvironmentRevision',authority=ENV,identity=identity('EnvironmentRevision','environment','1'),purpose='fixture-compatibility-test',scope=scope,claims=claims,source_cuts=[dict(source=copy.deepcopy(r),cuts=[dict(encoding=None,locator=None)]) for r in sources])
    return d
def fixtures(phase='restricted_test_admission',sources=None):
    d=declaration(sources);raw=c.encode(d,'Declaration');env=c.declaration_ref(raw)
    q=dict(encoding='veronica-environment-source-query-jcs-v1',phase=phase,request_id='fixture-read-1',environment=env,scope=copy.deepcopy(d['scope']),purpose=d['purpose'],required_sources=c.declared_sources(raw))
    if phase=='restricted_test_execution':q['admission']=dict(reference=ref('MinimumTestAdmissionDecision','BP02 Test Admission Authority','admission'),environment=copy.deepcopy(env))
    return q,reply(q),d
def reply(q):
    return dict(encoding='veronica-environment-source-read-jcs-v1',request_digest=c.digest(c.encode(q,'Query')),issuer=ENV,environment=copy.deepcopy(q['environment']),scope=copy.deepcopy(q['scope']),purpose=q['purpose'],disposition='current',current_head=copy.deepcopy(q['environment']),source_reports=[dict(source=copy.deepcopy(r),status='reported_usable',cut_token='unverified-fixture-cut') for r in q['required_sources']])
def assess(q,r,d):return c.assess(c.encode(q,'Query'),None if r is None else c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'))

class ContractTests(unittest.TestCase):
    def assert_unproven(self,result):
        self.assertEqual(result.assurance,'unverified_source_candidate')
        self.assertEqual(result.remaining_proofs,c.UNPROVEN)
        self.assertGreaterEqual(len(result.remaining_proofs),7)
        self.assertFalse(hasattr(result,'authorized'))
        self.assertFalse(hasattr(result,'source_authenticated'))
        self.assertFalse(hasattr(result,'gate_passed'))

    def test_admission_matching_bytes_still_require_original_sources(self):
        q,r,d=fixtures();out=assess(q,r,d);self.assertEqual(out.wire_outcome,'unresolved');self.assert_unproven(out)
        with self.assertRaises(dataclasses.FrozenInstanceError):out.assurance='verified'

    def test_execution_matching_bytes_still_require_original_sources(self):
        q,r,d=fixtures('restricted_test_execution');out=assess(q,r,d)
        self.assertEqual(out.wire_outcome,'unresolved');self.assert_unproven(out)

    def test_no_future_admission_or_execution_on_admission_phase(self):
        q,_,d=fixtures();q['admission']={'future':True}
        with self.assertRaises(c.Rejection):c.encode(q,'Query')

    def test_execution_requires_existing_admission(self):
        q,_,d=fixtures('restricted_test_execution');del q['admission']
        with self.assertRaises(c.Rejection):c.encode(q,'Query')

    def test_admission_environment_cannot_rebind(self):
        q,_,d=fixtures('restricted_test_execution');q['admission']['environment']['digest']='sha256:'+'b'*64
        with self.assertRaisesRegex(c.Rejection,'admission-environment-mismatch'):c.encode(q,'Query')

    def test_all_restricted_tests_recheck_environment_at_execution(self):
        for name in ('compatibility-test','security-test','replacement-test','witness-test'):
            with self.subTest(name=name):
                q,_,d=fixtures('restricted_test_execution');q['request_id']=name;r=reply(q)
                r['current_head']['identity']['revision']='2';r['current_head']['digest']='sha256:'+'b'*64
                self.assertEqual(assess(q,r,d).reason,'environment-head-mismatch')

    def test_source_drift_even_when_environment_head_and_digest_match(self):
        q,r,d=fixtures();r['source_reports'][0]['status']='invalidated'
        out=assess(q,r,d);self.assertEqual(out.reason,'supporting-source-invalidated');self.assert_unproven(out)

    def test_missing_read_is_unresolved(self):
        q,_,d=fixtures();self.assertEqual(assess(q,None,d).wire_outcome,'unresolved')

    def test_revoked_replaced_unknown_are_not_matches(self):
        for state,wanted in [('revoked','blocked'),('replaced','blocked'),('unknown','unresolved')]:
            with self.subTest(state=state):
                q,r,d=fixtures();r['disposition']=state;out=assess(q,r,d)
                self.assertEqual(out.wire_outcome,wanted);self.assert_unproven(out)

    def test_current_without_exact_head_is_blocked(self):
        q,r,d=fixtures();r['current_head']=None;self.assertEqual(assess(q,r,d).reason,'environment-head-mismatch')

    def test_cross_lineage_each_component(self):
        for key in ('business_application','client_application','tenant','principal'):
            with self.subTest(key=key):
                q,r,d=fixtures();r['scope'][key]['local_identity']='foreign'
                self.assertEqual(assess(q,r,d).reason,'scope-binding')

    def test_purpose_is_independent_binding(self):
        q,r,d=fixtures();r['purpose']='another-purpose';self.assertEqual(assess(q,r,d).reason,'purpose-binding')

    def test_wrong_environment_digest_is_independent_binding(self):
        q,r,d=fixtures();r['environment']['digest']='sha256:'+'b'*64
        self.assertEqual(assess(q,r,d).reason,'environment-binding')

    def test_response_for_old_request_or_other_phase(self):
        q,r,d=fixtures();q['request_id']='next-read';self.assertEqual(assess(q,r,d).reason,'request-binding')
        execution,_,execution_d=fixtures('restricted_test_execution');self.assertEqual(assess(execution,r,execution_d).reason,'request-binding')

    def test_missing_extra_or_changed_report_not_silently_repaired(self):
        for change in ('missing','extra','digest'):
            with self.subTest(change=change):
                q,r,d=fixtures()
                if change=='missing':r['source_reports'].pop()
                elif change=='extra':
                    x=copy.deepcopy(r['source_reports'][0]);x['source']['identity']['local_identity']='different';r['source_reports'].append(x)
                else:r['source_reports'][0]['source']['digest']='sha256:'+'b'*64
                r['source_reports'].sort(key=lambda x:c.common.canonical_json(x['source']))
                self.assertEqual(assess(q,r,d).reason,'declared-source-set-mismatch')

    def test_duplicate_version_and_conflicting_digest_rejected(self):
        for changed in (False,True):
            q,_,d=fixtures();x=copy.deepcopy(q['required_sources'][0])
            if changed:x['digest']='sha256:'+'b'*64
            q['required_sources'].append(x);q['required_sources'].sort(key=c.common.canonical_json)
            with self.assertRaisesRegex(c.Rejection,'source-identity-conflict'):c.encode(q,'Query')

    def test_order_is_verified_not_normalized(self):
        q,_,d=fixtures();q['required_sources'].reverse()
        with self.assertRaisesRegex(c.Rejection,'source-order'):c.encode(q,'Query')

    def test_unknown_and_unavailable_support_stay_unresolved(self):
        for status in ('unknown','unavailable'):
            q,r,d=fixtures();r['source_reports'][0]['status']=status
            self.assertEqual(assess(q,r,d).wire_outcome,'unresolved')

    def test_explicit_missing_cut_does_not_fabricate_source_knowledge(self):
        for status,wanted in [('unknown','unresolved'),('unavailable','unresolved'),('invalidated','blocked')]:
            with self.subTest(status=status):
                q,r,d=fixtures();r['source_reports'][0].update(status=status,cut_token=None)
                out=assess(q,r,d);self.assertEqual(out.wire_outcome,wanted);self.assert_unproven(out)

    def test_usable_source_still_requires_a_locator(self):
        q,r,d=fixtures();r['source_reports'][0]['cut_token']=None
        with self.assertRaises(c.Rejection):assess(q,r,d)

    def test_shared_identity_constraints_do_not_allow_wrong_spaces_or_extra_fields(self):
        for place in ('environment','admission','source','scope'):
            with self.subTest(place=place):
                q,_,d=fixtures('restricted_test_execution')
                value={'environment':q['environment']['identity'],'admission':q['admission']['reference']['identity'],'source':q['required_sources'][0]['identity'],'scope':q['scope']['tenant']}[place]
                original_space=value['space'];value['space']='wrong-space'
                with self.assertRaises(c.Rejection):c.encode(q,'Query')
                value['space']=original_space;value['unexpected']='extra'
                with self.assertRaises(c.Rejection):c.encode(q,'Query')

    def test_forged_authentication_flags_signatures_and_raw_credentials_rejected(self):
        for name in ('authenticated','signature','raw_credential','authorized','gate_result'):
            q,r,d=fixtures();r[name]='self-certified'
            with self.assertRaises(c.Rejection):assess(q,r,d)

    def test_wrong_environment_issuer_and_reference_owner(self):
        q,r,d=fixtures();r['issuer']='collector'
        with self.assertRaises(c.Rejection):assess(q,r,d)
        q,_,d=fixtures();q['environment']['authority']='Worker'
        with self.assertRaises(c.Rejection):c.encode(q,'Query')

    def test_unknown_source_owner_cannot_override_declaration_and_wrong_space_rejects(self):
        for field in ('authority','type'):
            q,_,d=fixtures();q['required_sources'][0][field]='unknown'
            q['required_sources'].sort(key=c.common.canonical_json)
            if field=='type':
                with self.assertRaises(c.Rejection):c.encode(q,'Query')
            else:self.assertEqual(assess(q,reply(q),d).reason,'query-declared-source-set-mismatch')

    def test_matching_forged_read_and_historical_token_never_authenticate(self):
        q,r,d=fixtures();r['source_reports'][0]['cut_token']='arbitrary-old-self-claimed-cut'
        out=assess(q,r,d);self.assertEqual(out.wire_outcome,'unresolved');self.assert_unproven(out)

    def test_shared_omission_does_not_prove_true_declared_closure(self):
        q,_,d=fixtures();q['required_sources']=q['required_sources'][:1];out=assess(q,reply(q),d)
        self.assertEqual(out.wire_outcome,'blocked')
        self.assertEqual(out.reason,'query-declared-source-set-mismatch')
        self.assert_unproven(out)

    def test_no_universal_head_for_immutable_source_versions(self):
        q,_,d=fixtures();a=ref('ContractRevision','Contract revision authority','contract','1')
        b=ref('ContractRevision','Contract revision authority','contract','2','b')
        q,r,d=fixtures(sources=[a,b])
        out=assess(q,r,d);self.assertEqual(out.wire_outcome,'unresolved');self.assert_unproven(out)

    def test_exact_nfc_no_alias_or_implicit_current(self):
        q,_,d=fixtures();q['purpose']='e\u0301'
        with self.assertRaises(c.Rejection):c.encode(q,'Query')
        q,_,d=fixtures();q['environment']['identity']['revision']='current'
        with self.assertRaises(c.Rejection):c.encode(q,'Query')

    def test_duplicate_keys_whitespace_bom_and_numbers_rejected(self):
        q,_,d=fixtures();raw=c.encode(q,'Query')
        variants=[b' '+raw,b'\xef\xbb\xbf'+raw,raw[:-1]+b',"phase":"restricted_test_admission"}',raw.replace(b'"fixture-read-1"',b'true'),raw.replace(b'"fixture-read-1"',b'1.0')]
        for raw in variants:
            with self.subTest(raw=raw[:15]):
                with self.assertRaises(c.Rejection):c.decode(raw,'Query')

    def test_size_depth_runtime_objects_and_unknown_message_kind(self):
        q,_,d=fixtures()
        with self.assertRaises(c.Rejection):c.assess(q)
        with self.assertRaises(c.Rejection):c.decode(b'['*34+b']'*34,'Query')
        with self.assertRaises(c.Rejection):c.decode(b'x'*65537,'Query')
        with self.assertRaises(c.Rejection):c.decode(b'{}','https://example.invalid/schema')
        q['environment']['identity']['revision']=object()
        with self.assertRaises(c.Rejection):c.encode(q,'Query')

    def test_fixture_covers_all_supported_original_source_owners(self):
        q,_,d=fixtures()
        owners={'ContractRevision':'Contract revision authority','ApplicationDependencyLockRevision':'Application dependency-lock authority','ApplicationBaselineRevision':'Application baseline authority','PlatformIntegrationRevision':'Application integration authority','DeploymentRevision':'Deployment configuration authority'}
        q,r,d=fixtures(sources=[ref(k,o,k) for k,o in owners.items()])
        self.assertEqual(assess(q,r,d).wire_outcome,'unresolved')

if __name__=='__main__':unittest.main()
