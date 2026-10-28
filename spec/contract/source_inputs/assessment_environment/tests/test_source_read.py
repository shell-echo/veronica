"""Untrusted original-owner read messages; no real reader, keys or permission."""
import copy
import unittest
import contract as c
from test_contract import reply,ref
from test_declaration import bind
from test_source_cut import source,environment,read_context

def owner_reply(q,source_ref,status='reported_usable',access='reported_allowed',token='unverified-original-owner-current-cut'):
    query=c.contract_read_query(c.encode(q,'Query'),source_ref,read_context_raw=read_context(q))
    return dict(encoding='veronica-contract-source-read-candidate-jcs-v1',request_digest=c.digest(query),
                issuer='Contract revision authority',source=copy.deepcopy(source_ref),
                status=status,read_access=access,cut_token=token)

def assess(q,r,d,raw,*reads):
    from authorization_fixtures import inputs
    ctx=read_context(q)
    return c.assess(c.encode(q,'Query'),None if r is None else c.encode(r,'ReadCandidate'),
                    declaration_raw=c.encode(d,'Declaration'),source_contents=() if raw is None else (raw,),
                    source_reads=tuple(c.encode(x,'ContractReadCandidate') for x in reads),read_context_raw=ctx,**inputs(q,d,ctx))

class SourceReadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Immutable synthetic bytes only. Every assessment revalidates native inputs.
        cls.base=environment(source())

    def fixture(self):
        q,r,d,raw=copy.deepcopy(self.base)
        return q,r,d,raw,owner_reply(q,q['required_sources'][0])

    def test_query_binds_full_environment_query_source_and_immutable_cut(self):
        q,_,_,_,read=self.fixture();raw=c.contract_read_query(c.encode(q,'Query'),read['source'],read_context_raw=read_context(q))
        value=c.decode(raw,'ContractReadQuery')
        self.assertEqual(value['environment_query_digest'],c.digest(c.encode(q,'Query')))
        self.assertEqual(value['source'],read['source']);self.assertEqual(value['original_cut']['locator'],read['source']['digest'])
        self.assertNotIn('current_head',value);self.assertEqual(read['request_digest'],c.digest(raw))

    def test_original_owner_response_is_required_even_with_env_usable_and_content(self):
        q,r,d,raw,_=self.fixture();out=assess(q,r,d,raw)
        self.assertEqual(out.reason,'missing-contract-source-read');self.assertEqual(out.wire_outcome,'unresolved')

    def test_complete_matching_candidate_still_needs_auth_current_and_handling(self):
        q,r,d,raw,read=self.fixture();out=assess(q,r,d,raw,read)
        self.assertEqual(out.reason,'source-authentication-currentness-unproven');self.assertEqual(out.wire_outcome,'unresolved')
        self.assertEqual(out.remaining_proofs,c.UNPROVEN);self.assertEqual(out.assurance,'unverified_source_candidate')
        for flag in ('authorized','authenticated','gate_passed','source_authenticated'):self.assertFalse(hasattr(out,flag))

    def test_changed_request_phase_and_admission_do_not_accept_old_source_response(self):
        for fault in ('request','phase','admission'):
            q,_,d,raw,read=self.fixture()
            if fault=='request':q['request_id']='next-consumption'
            else:
                q['phase']='restricted_test_execution'
                q['admission']=dict(reference=ref('MinimumTestAdmissionDecision','BP02 Test Admission Authority','one'),environment=copy.deepcopy(q['environment']))
                if fault=='admission':
                    read=owner_reply(q,q['required_sources'][0]);q['admission']['reference']['identity']['revision']='2'
            with self.assertRaisesRegex(c.Rejection,'contract-read-request-binding'):assess(q,reply(q),d,raw,read)

    def test_changed_scope_purpose_environment_or_source_set_binds_new_request(self):
        for fault in ('scope','purpose','environment','source_set'):
            q,_,d,raw,read=self.fixture()
            if fault=='scope':d['scope']['principal']['local_identity']='other-principal'
            elif fault=='purpose':d['purpose']='other-purpose'
            elif fault=='environment':d['identity']['revision']='2'
            else:
                other=ref('fixture-original-observation','other-original-owner','other');del other['identity']['revision']
                d['claims']['topology']['sources'].append(other);d['claims']['topology']['sources'].sort(key=c.common.canonical_json)
                d['source_cuts'].append(dict(source=other,cuts=[dict(encoding=None,locator=None)]))
                d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
            q,r=bind(d)
            with self.assertRaisesRegex(c.Rejection,'contract-read-request-binding'):assess(q,r,d,raw,read)

    def test_wrong_original_owner_kind_source_and_self_proof_fields_reject(self):
        for fault in ('issuer','type','source_digest','revision','authenticated','authorized','signature','current_head','gate_passed'):
            q,r,d,raw,read=self.fixture()
            if fault=='issuer':read['issuer']='BP05 Assessment Environment Authority'
            elif fault=='type':read['source']['type']='ApplicationBaselineRevision'
            elif fault=='source_digest':read['source']['digest']='sha256:'+'0'*64
            elif fault=='revision':read['source']['identity']['revision']='2'
            else:read[fault]='self-claim'
            with self.assertRaises(c.Rejection):assess(q,r,d,raw,read)

    def test_source_query_cannot_select_unlisted_ref_or_rebind_original_cut(self):
        q,_,_,_,read=self.fixture();other=copy.deepcopy(read['source']);other['digest']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'contract-read-source-not-requested'):c.contract_read_query(c.encode(q,'Query'),other,read_context_raw=read_context(q))
        query=c.decode(c.contract_read_query(c.encode(q,'Query'),read['source'],read_context_raw=read_context(q)),'ContractReadQuery')
        query['original_cut']['locator']='sha256:'+'0'*64
        with self.assertRaisesRegex(c.Rejection,'contract-read-original-cut'):c.encode(query,'ContractReadQuery')
        with self.assertRaises(c.Rejection):c.contract_read_query(c.encode(q,'Query'),object(),read_context_raw=read_context(q))

    def test_duplicate_or_extra_response_cannot_be_silently_deduplicated(self):
        q,r,d,raw,read=self.fixture()
        with self.assertRaisesRegex(c.Rejection,'contract-read-duplicate'):assess(q,r,d,raw,read,read)
        extra=copy.deepcopy(read);extra['source']['identity']['local_identity']='unrequested'
        with self.assertRaisesRegex(c.Rejection,'contract-read-source-binding'):assess(q,r,d,raw,read,extra)

    def test_original_owner_negative_blocks_env_positive_or_unknown_or_missing(self):
        for fault in ('invalidated','reported_denied'):
            for env in ('positive','unknown','missing'):
                q,r,d,raw,read=self.fixture()
                if fault=='invalidated':read['status']='invalidated';read['cut_token']=None
                else:read['read_access']='reported_denied'
                if env=='unknown':r['disposition']='unknown'
                elif env=='missing':r=None
                out=assess(q,r,d,raw,read)
                self.assertEqual(out.wire_outcome,'blocked')
                self.assertEqual(out.reason,'contract-source-invalidated' if fault=='invalidated' else 'contract-source-read-denied')

    def test_unknown_unavailable_and_read_access_unknown_are_distinct_unresolved(self):
        for fault in ('unknown','unavailable','access'):
            q,r,d,raw,read=self.fixture()
            if fault=='access':read['read_access']='unknown'
            else:read['status']=fault;read['cut_token']=None
            out=assess(q,r,d,raw,read);self.assertEqual(out.wire_outcome,'unresolved')
            self.assertEqual(out.reason,'contract-source-read-access-unknown' if fault=='access' else 'contract-source-currentness-unknown')
        q,r,d,raw,read=self.fixture();read['status']='unknown';read['cut_token']=None;r['disposition']='revoked'
        self.assertEqual(assess(q,r,d,raw,read).reason,'environment-invalidated')

    def test_all_bound_owner_responses_are_consumed_before_any_unknown(self):
        q,_,d,raw,read=self.fixture();second=copy.deepcopy(read['source']);second['identity']['local_identity']='second'
        d['claims']['topology']['sources'].append(second);d['claims']['topology']['sources'].sort(key=c.common.canonical_json)
        d['source_cuts'].append(dict(source=second,cuts=[dict(encoding=c.CONTRACT_CONTENT,locator=second['digest'])]))
        d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']));q,r=bind(d)
        first=owner_reply(q,read['source'],status='unknown',token=None);last=owner_reply(q,second,status='invalidated',token=None)
        for reads in ((first,last),(last,first)):
            self.assertEqual(assess(q,r,d,raw,*reads).reason,'contract-source-invalidated')

    def test_unknown_other_type_does_not_hide_known_contract_negative(self):
        q,_,d,raw,read=self.fixture();other=ref('fixture-original-observation','other-original-owner','other');del other['identity']['revision']
        d['claims']['topology']['sources'].append(other);d['claims']['topology']['sources'].sort(key=c.common.canonical_json)
        d['source_cuts'].append(dict(source=other,cuts=[dict(encoding=None,locator=None)]));d['source_cuts'].sort(key=lambda x:c.common.canonical_json(x['source']))
        q,r=bind(d);read=owner_reply(q,read['source'],status='invalidated',token=None)
        self.assertEqual(assess(q,r,d,raw,read).reason,'contract-source-invalidated')

    def test_fresh_token_never_equals_original_cut_and_response_never_replaces_content(self):
        q,r,d,raw,read=self.fixture();read['cut_token']='fresh-owner-read-not-immutable-content-digest'
        self.assertEqual(assess(q,r,d,raw,read).reason,'source-authentication-currentness-unproven')
        self.assertEqual(assess(q,r,d,None,read).reason,'missing-contract-source-content')
        d['source_cuts'][0]['cuts'][0]['encoding']='other-cut-codec';q,r=bind(d);read=owner_reply(q,read['source'])
        with self.assertRaisesRegex(c.Rejection,'contract-read-declared-cut-binding'):assess(q,r,d,raw,read)

    def test_nonusable_token_gap_and_usable_nonempty_token_rules(self):
        q,_,_,_,read=self.fixture()
        for status in ('invalidated','unknown','unavailable'):
            value=owner_reply(q,read['source'],status=status,token=None)
            self.assertIsNone(c.decode(c.encode(value,'ContractReadCandidate'),'ContractReadCandidate')['cut_token'])
        for bad in (None,''):
            value=owner_reply(q,read['source'],token=bad)
            with self.assertRaises(c.Rejection):c.encode(value,'ContractReadCandidate')

    def test_owner_read_wire_is_canonical_and_sequence_is_bounded(self):
        q,r,d,raw,read=self.fixture();wire=c.encode(read,'ContractReadCandidate')
        for bad in (b' '+wire,wire+b'\n',b'\xef\xbb\xbf'+wire):
            with self.assertRaises(c.Rejection):c.decode(bad,'ContractReadCandidate')
        for bad in ([wire],(wire,)*65):
            with self.assertRaisesRegex(c.Rejection,'contract-read-sequence'):
                c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),source_reads=bad)

if __name__=='__main__':unittest.main()
