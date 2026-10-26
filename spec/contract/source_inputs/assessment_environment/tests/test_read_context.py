"""Explicit untrusted read context and no premature native-content validation."""
import copy
import unittest
from unittest.mock import patch
import contract as c
from test_contract import reply
from test_source_cut import source,environment,read_context

def owner_reply(q,ctx,status='reported_usable',access='reported_allowed'):
    ref=q['required_sources'][0]
    request=c.contract_read_query(c.encode(q,'Query'),ref,read_context_raw=ctx)
    return c.encode(dict(encoding='veronica-contract-source-read-candidate-jcs-v1',issuer='Contract revision authority',
                         request_digest=c.digest(request),source=ref,status=status,read_access=access,
                         cut_token='unverified-fresh-owner-cut' if status=='reported_usable' else None),'ContractReadCandidate')

class ReadContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.base=environment(source())

    def fixture(self):
        q,r,d,raw=copy.deepcopy(self.base);ctx=read_context(q)
        return q,r,d,raw,ctx,owner_reply(q,ctx)

    def assess(self,q,r,d,raw,ctx,read):
        from authorization_fixtures import inputs
        return c.assess(c.encode(q,'Query'),None if r is None else c.encode(r,'ReadCandidate'),
                        declaration_raw=c.encode(d,'Declaration'),source_contents=(raw,),
                        source_reads=() if read is None else (read,),read_context_raw=ctx,**inputs(q,d,ctx))

    def test_explicit_actor_and_recipient_are_not_environment_owner_or_authenticated(self):
        q,r,d,raw,ctx,read=self.fixture();value=c.decode(ctx,'ContractReadContext')
        self.assertNotEqual(value['actor']['scope']['principal'],q['scope']['principal'])
        self.assertNotEqual(value['destination']['principal'],q['scope']['principal'])
        request=c.decode(c.contract_read_query(c.encode(q,'Query'),q['required_sources'][0],read_context_raw=ctx),'ContractReadQuery')
        self.assertEqual(request['context'],value)
        out=self.assess(q,r,d,raw,ctx,read)
        self.assertEqual(out.reason,'source-authentication-currentness-unproven');self.assertEqual(out.wire_outcome,'unresolved')
        self.assertEqual(out.assurance,'unverified_source_candidate');self.assertEqual(out.remaining_proofs,c.UNPROVEN)

    def test_actor_destination_and_representation_change_independent_request_digest(self):
        q,_,_,_,ctx,_=self.fixture();ref=q['required_sources'][0]
        original=c.contract_read_query(c.encode(q,'Query'),ref,read_context_raw=ctx)
        for field in ('actor','destination','representation'):
            value=c.decode(ctx,'ContractReadContext')
            if field=='actor':value['actor']['scope']['principal']['local_identity']='other-reader'
            elif field=='destination':value['destination']['principal']['local_identity']='other-recipient'
            else:value['representation']='source_reference'
            changed=c.encode(value,'ContractReadContext')
            self.assertNotEqual(c.contract_read_query(c.encode(q,'Query'),ref,read_context_raw=changed),original)

    def test_old_owner_response_cannot_cross_actor_recipient_or_representation(self):
        for field in ('actor','destination','representation'):
            q,r,d,raw,ctx,read=self.fixture();value=c.decode(ctx,'ContractReadContext')
            if field=='actor':value['actor']['scope']['principal']['local_identity']='other-reader'
            elif field=='destination':value['destination']['principal']['local_identity']='other-recipient'
            else:value['representation']='source_reference'
            with patch.object(c,'_source_contents',side_effect=AssertionError('premature content parse')):
                with self.assertRaisesRegex(c.Rejection,'contract-read-request-binding'):
                    self.assess(q,r,d,raw,c.encode(value,'ContractReadContext'),read)

    def test_context_cannot_cross_product_client_or_tenant(self):
        for target in ('actor','destination'):
            for field in ('business_application','client_application','tenant'):
                q,r,d,raw,ctx,read=self.fixture();value=c.decode(ctx,'ContractReadContext')
                scope=value['actor']['scope'] if target=='actor' else value['destination']
                scope[field]['local_identity']='foreign'
                with self.assertRaisesRegex(c.Rejection,'contract-read-context-lineage'):
                    self.assess(q,r,d,raw,c.encode(value,'ContractReadContext'),read)

    def test_missing_context_has_no_default_actor_and_never_parses_content(self):
        q,r,d,raw,_,read=self.fixture()
        with self.assertRaises(TypeError):c.contract_read_query(c.encode(q,'Query'),q['required_sources'][0])
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature content parse')):
            out=self.assess(q,r,d,b'{}',None,read)
        self.assertEqual(out.reason,'missing-contract-read-context');self.assertEqual(out.wire_outcome,'unresolved')

    def test_missing_fields_unknown_branches_and_self_proof_are_rejected(self):
        q,_,_,_,ctx,_=self.fixture()
        for fault in ('actor','destination','representation','branch','action','authenticated','authorized','handling_allowed'):
            value=c.decode(ctx,'ContractReadContext')
            if fault in ('actor','destination','representation'):del value[fault]
            elif fault=='branch':value['actor']['kind']='service_actor'
            elif fault=='action':value['action']='arbitrary-effect'
            else:value[fault]='self-claim'
            with self.assertRaises(c.Rejection):c.encode(value,'ContractReadContext')
        value=c.decode(ctx,'ContractReadContext');value['representation']='redacted-without-defined-codec'
        with self.assertRaises(c.Rejection):c.encode(value,'ContractReadContext')

    def test_reference_only_never_upgrades_to_content_even_when_bytes_are_supplied(self):
        q,r,d,_,ctx,_=self.fixture();value=c.decode(ctx,'ContractReadContext');value['representation']='source_reference'
        ctx=c.encode(value,'ContractReadContext');read=owner_reply(q,ctx)
        with patch.object(c,'_source_contents',side_effect=AssertionError('premature content parse')):
            out=self.assess(q,r,d,b'{}',ctx,read)
        self.assertEqual(out.reason,'contract-read-reference-only');self.assertEqual(out.wire_outcome,'unresolved')

    def test_reported_denial_and_invalidation_precede_content_validation(self):
        for status,access,reason in [('reported_usable','reported_denied','contract-source-read-denied'),('invalidated','reported_allowed','contract-source-invalidated')]:
            q,r,d,_,ctx,_=self.fixture();read=owner_reply(q,ctx,status,access)
            with patch.object(c,'_source_contents',side_effect=AssertionError('premature content parse')):
                out=self.assess(q,r,d,b'{}',ctx,read)
            self.assertEqual(out.wire_outcome,'blocked');self.assertEqual(out.reason,reason)

    def test_owner_unknown_unavailable_and_access_unknown_precede_content(self):
        for status,access in [('unknown','reported_allowed'),('unavailable','reported_allowed'),('reported_usable','unknown')]:
            q,r,d,_,ctx,_=self.fixture();read=owner_reply(q,ctx,status,access)
            with patch.object(c,'_source_contents',side_effect=AssertionError('premature content parse')):
                out=self.assess(q,r,d,b'{}',ctx,read)
            self.assertEqual(out.wire_outcome,'unresolved');self.assertIn('unknown',out.reason)

    def test_environment_negative_unknown_or_missing_also_precedes_content(self):
        for state in ('revoked','unknown','missing'):
            q,r,d,_,ctx,read=self.fixture()
            if state=='missing':r=None
            else:r['disposition']=state
            with patch.object(c,'_source_contents',side_effect=AssertionError('premature content parse')):
                out=self.assess(q,r,d,b'{}',ctx,read)
            self.assertEqual(out.wire_outcome,'blocked' if state=='revoked' else 'unresolved')

    def test_explicit_content_context_still_validates_every_native_byte(self):
        q,r,d,_,ctx,read=self.fixture()
        with self.assertRaises(c.Rejection):self.assess(q,r,d,b'{}',ctx,read)

    def test_read_request_context_is_required_closed_and_canonical(self):
        q,_,_,_,ctx,_=self.fixture()
        raw=c.contract_read_query(c.encode(q,'Query'),q['required_sources'][0],read_context_raw=ctx)
        request=c.decode(raw,'ContractReadQuery');del request['context']
        with self.assertRaises(c.Rejection):c.encode(request,'ContractReadQuery')
        for bad in (b' '+ctx,ctx+b'\n',b'\xef\xbb\xbf'+ctx):
            with self.assertRaises(c.Rejection):c.decode(bad,'ContractReadContext')

    def test_missing_owner_response_or_content_does_not_gain_permission_from_context(self):
        q,r,d,raw,ctx,_=self.fixture();out=self.assess(q,r,d,raw,ctx,None)
        self.assertEqual(out.reason,'missing-contract-source-read');self.assertEqual(out.wire_outcome,'unresolved')
        from authorization_fixtures import inputs
        from handling_fixtures import source_reads
        out=c.assess(c.encode(q,'Query'),c.encode(r,'ReadCandidate'),declaration_raw=c.encode(d,'Declaration'),read_context_raw=ctx,source_reads=source_reads(q,d,ctx),**inputs(q,d,ctx))
        self.assertEqual(out.reason,'missing-contract-source-content')

    def test_context_does_not_weaken_full_environment_request_binding(self):
        q,_,d,raw,ctx,read=self.fixture();q['request_id']='changed-consumption'
        with self.assertRaisesRegex(c.Rejection,'contract-read-request-binding'):
            self.assess(q,reply(q),d,raw,ctx,read)

if __name__=='__main__':unittest.main()
