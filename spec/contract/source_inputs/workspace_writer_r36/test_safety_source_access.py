from dataclasses import replace
import hmac
import unittest

from . import merge_admissions as merge
from . import safety_source_access as reads
from . import test_merge_admissions as refs
from . import test_merge_preconditions as fixtures


class SafetySourceReadTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.MergePreconditionsTests()
        self.fixture.setUp()
        self.calls = []
        self.evidence_payloads = dict(zip(
            (merge.CONTEXT, 'Content Safety Authority'), reads.expected_payloads(self.fixture.safety_evidence),
        ))
        self.access = reads.ReadAccess(self.read_trust, self.admission, self.read_current, self.read_source, self.verify)

    @staticmethod
    def sign(material, message):
        key = f'fixture key for {material.issuer} {material.revision}'.encode()
        return hmac.digest(key, message, 'sha256')

    def verify(self, material, message, proof):
        return hmac.compare_digest(self.sign(material, message), proof)

    def read_trust(self, owner, request):
        material = refs.ref(owner, 'SourceVerificationMaterial', 'signature-key')
        checkpoint = refs.ref(merge.AUTHORIZATION, 'SourceTrustCheckpoint', f'policy-for-{owner}')
        return reads.Trust(material, checkpoint, request.observed_at, 'current')

    def admission(self, request, use_operation_oad=False):
        owner = request.targets[0].subject.issuer
        roles = (
            ('reader', 'Lineage Authority', 'OperationActorRef', 'authenticated'),
            ('handling', merge.HANDLING, 'DataHandlingDecision', 'allowed'),
            ('authorization', merge.AUTHORIZATION, 'OperationAuthorizationDecision', 'authorized'),
            ('disclosure', owner, 'SourceDisclosureDecision', 'allowed'),
        )
        predecessor = None
        records = []
        for role, issuer, kind, outcome in roles:
            source = refs.source(issuer, kind, f'{owner}-{role}')
            subject = source.subject
            if role == 'reader':
                subject = request.action.merge.request.actor
            else:
                if use_operation_oad and role == 'authorization':
                    subject = self.fixture.authorization.decision.subject
                subject = replace(subject, digest=reads.decision_digest(request, role, subject, predecessor, outcome))
            record = reads.Attestation(replace(source, subject=subject), predecessor, outcome, b'')
            trust = self.read_trust(issuer, request)
            proof = self.sign(trust.material, reads.admission_message(request, role, record, trust))
            records.append(replace(record, proof=proof))
            predecessor = record.source
        return tuple(records)

    def read_current(self, request, admission):
        issuer = admission.subject.issuer
        checkpoint = refs.ref(issuer, 'ReadAdmissionCurrent', f'current-{admission.subject.identity.local_identity}')
        current = reads.CurrentAdmission(admission, checkpoint, request.observed_at, 'current', b'')
        return replace(current, proof=self.sign(self.read_trust(issuer, request).material,
                                                reads.current_message(request, current, self.read_trust(issuer, request))))

    def read_source(self, request, disclosure, admission_checkpoint, checkpoint):
        owner = request.targets[0].subject.issuer
        self.calls.append(owner)
        response = reads.ReadResponse(disclosure, admission_checkpoint, checkpoint, self.evidence_payloads[owner], b'')
        trust = self.read_trust(owner, request)
        return replace(response, proof=self.sign(trust.material, reads.source_message(request, response, trust)))

    def assert_read_unresolved(self, access):
        result = self.fixture.compare(safety_reads=access)
        self.assertEqual((result.state, result.reason), ('unresolved', 'workspace-safety-source-reads'))

    def test_authorized_reads_deliver_exact_context_and_safety_bytes(self):
        self.assertEqual(self.fixture.compare(safety_reads=self.access).state, 'revalidated')
        self.assertEqual(self.calls, [merge.CONTEXT, 'Content Safety Authority'])

    def test_either_missing_admission_or_bad_role_proof_prevents_all_reads(self):
        for failed_owner in self.evidence_payloads:
            for index in (None, 0, 1, 2, 3):
                with self.subTest(owner=failed_owner, index=index):
                    def admission(request):
                        original = self.admission(request)
                        if request.targets[0].subject.issuer != failed_owner:
                            return original
                        if index is None:
                            return None
                        return (*original[:index], replace(original[index], proof=b'bad'), *original[index + 1:])

                    self.assert_read_unresolved(replace(self.access, read_admission=admission))
                    self.assertEqual(self.calls, [])

    def test_read_cannot_borrow_the_merge_authorization_or_a_second_read_admission(self):
        self.assert_read_unresolved(replace(self.access, read_admission=lambda query: self.admission(query, True)))
        first = None

        def repeated_admission(query):
            nonlocal first
            if first is None:
                first = self.admission(query)
            return first

        self.assert_read_unresolved(replace(self.access, read_admission=repeated_admission))
        self.assertEqual(self.calls, [])

    def test_drift_after_first_read_blocks_the_second(self):
        def trust(owner, request):
            current = self.read_trust(owner, request)
            if self.calls and owner == 'Content Safety Authority':
                return replace(current, state='revoked')
            return current

        self.assert_read_unresolved(replace(self.access, read_trust=trust))
        self.assertEqual(self.calls, [merge.CONTEXT])

    def test_revoked_disclosure_blocks_second_read_even_when_its_admission_proof_is_valid(self):
        def current(query, admission):
            original = self.read_current(query, admission)
            if self.calls and admission.subject.issuer == 'Content Safety Authority':
                return replace(original, state='revoked')
            return original

        self.assert_read_unresolved(replace(self.access, read_current=current))
        self.assertEqual(self.calls, [merge.CONTEXT])

    def test_reader_source_cut_is_a_required_predecessor_of_read_handling(self):
        def admission(query):
            reader, *decisions = self.admission(query)
            cut = replace(reader.source.cut, revision='different-reader-cut')
            changed = replace(reader, source=replace(reader.source, cut=cut))
            trust = self.read_trust(changed.source.subject.issuer, query)
            proof = self.sign(trust.material, reads.admission_message(query, 'reader', changed, trust))
            return (replace(changed, proof=proof), *decisions)

        self.assert_read_unresolved(replace(self.access, read_admission=admission))
        self.assertEqual(self.calls, [])

    def test_read_callback_cannot_reenter_the_protected_boundary(self):
        def read_source(query, disclosure, admission_checkpoint, checkpoint):
            before = len(self.calls)
            self.assert_read_unresolved(access)
            self.assertEqual(len(self.calls), before)
            return self.read_source(query, disclosure, admission_checkpoint, checkpoint)

        access = replace(self.access, read_source=read_source)
        self.assertEqual(self.fixture.compare(safety_reads=access).state, 'revalidated')
        self.assertEqual(self.calls, [merge.CONTEXT, 'Content Safety Authority'])

    def test_response_requires_exact_payload_disclosure_cut_and_signature(self):
        for field in ('payload', 'disclosure', 'admission_checkpoint', 'trust_checkpoint', 'proof'):
            with self.subTest(field=field):
                self.calls.clear()

                def read_source(query, disclosure, admission_checkpoint, checkpoint):
                    response = self.read_source(query, disclosure, admission_checkpoint, checkpoint)
                    value = getattr(response, field)
                    if type(value) is bytes:
                        changed = b'wrong bytes'
                    elif type(value) is merge.Source:
                        changed = replace(value, cut=replace(value.cut, revision='old'))
                    else:
                        changed = replace(value, revision='old')
                    return replace(response, **{field: changed})

                self.assert_read_unresolved(replace(self.access, read_source=read_source))
                self.assertEqual(self.calls, [merge.CONTEXT])

    def test_old_source_signature_cannot_authorize_another_action_time(self):
        responses = []

        def record_response(*args):
            response = self.read_source(*args)
            responses.append(response)
            return response

        self.assertEqual(self.fixture.compare(safety_reads=replace(self.access, read_source=record_response)).state,
                         'revalidated')
        self.fixture.safety_evidence = replace(self.fixture.safety_evidence, observed_at=16)
        self.assert_read_unresolved(replace(self.access, read_source=lambda *_: responses[0]))

    def test_response_signature_binds_exact_disclosure_cut_and_current_checkpoint(self):
        recorded = []

        def capture(*args):
            response = self.read_source(*args)
            recorded.append(response)
            return response

        self.assertEqual(self.fixture.compare(safety_reads=replace(self.access, read_source=capture)).state,
                         'revalidated')
        old = recorded[0]

        def stale_signature(_, disclosure, admission_checkpoint, checkpoint):
            return replace(old, disclosure=disclosure, admission_checkpoint=admission_checkpoint,
                           trust_checkpoint=checkpoint)

        def new_admission(query):
            *predecessors, disclosure = self.admission(query)
            source = replace(disclosure.source, cut=replace(disclosure.source.cut, revision='r2'))
            changed = replace(disclosure, source=source)
            trust = self.read_trust(source.subject.issuer, query)
            proof = self.sign(trust.material, reads.admission_message(query, 'disclosure', changed, trust))
            return (*predecessors, replace(changed, proof=proof))

        def new_current(query, source):
            current = self.read_current(query, source)
            if source.subject.kind != 'SourceDisclosureDecision':
                return current
            changed = replace(current, checkpoint=replace(current.checkpoint, revision='r2'))
            trust = self.read_trust(source.subject.issuer, query)
            return replace(changed, proof=self.sign(trust.material, reads.current_message(query, changed, trust)))

        for access in (replace(self.access, read_admission=new_admission),
                       replace(self.access, read_current=new_current)):
            self.assertEqual(self.fixture.compare(safety_reads=access).state, 'revalidated')
            self.assert_read_unresolved(replace(access, read_source=stale_signature))
