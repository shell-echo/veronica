from dataclasses import replace
import hashlib
import unittest

from .current_verification import AuthorizationObservation, HandlingObservation, ReadRequest
from .inline_closure import InlineMember
from .model import Evidence
from .protected_resolution import ResolutionFrame
from .redacted_proof import ExportObservation, OriginalEvidence, Projection, ProjectionRule, RetentionObservation, compare_redacted, verdict_proof_bytes
from .test_model import ref


class RedactedProof(unittest.TestCase):
    def setUp(self):
        self.original = OriginalEvidence(
            ref('Fixture Issuer', 'original'), ref('Contract revision authority', 'subject'),
            ref('Fixture Source', 'source-cut'), 'obligation-one', 'failed', 'required-check-failed',
        )
        self.payloads = tuple(self.proof(name, data) for name, data in (
            ('original-verdict', verdict_proof_bytes(self.original)), ('source-binding', b'selected source proof'),
        ))
        proof = tuple(payload.reference for payload in self.payloads)
        self.rule = ProjectionRule(ref('Fixture Rule Authority', 'rule'), self.original, 'redacted-proof', proof, proof[0], True)
        self.projection = Projection(ref('Fixture Transformer', 'projection'), self.original, self.rule.reference,
                                     ref('Fixture Transformer', 'transformation'), 'redacted-proof', proof)
        self.reader = ref('Lineage Authority', 'reader')
        self.destination = 'review-consumer'
        self.policy = ref('BP03 Authorization Authority', 'policy')
        self.retention = RetentionObservation(
            ref('Data Lifecycle Authority', 'retention'), self.original.reference, self.original.source_cut,
            self.projection.reference, 'erased', 'permitted', 20, 22,
        )
        self.export = ExportObservation(ref('Export Governance Authority', 'export'), self.projection.reference,
                                        self.retention.reference, 'redacted-proof', self.reader, self.destination,
                                        self.policy, 'eligible', 20, 22)
        evidence = Evidence(self.projection.reference, 'redacted-proof', ref('Fixture Transformer', 'issuer'),
                            ref('BP05 Gate Definition Authority', 'definition'), self.original.subject,
                            ref('Fixture Runner', 'execution'), 'scope-one')
        request = ReadRequest(ref('Fixture Runner', 'request'), self.reader, ref('Lineage Authority', 'lineage'),
                              'consume-redacted-evidence-proof', 'review-proof', 'redacted-proof', self.destination,
                              ref('Fixture Environment', 'review-environment'), evidence, self.export.reference,
                              self.retention.reference.digest)
        handling = HandlingObservation(ref('Data Handling Authority', 'handling'), request, 20, 22, 'allowed')
        authorization = AuthorizationObservation(ref('BP03 Authorization Authority', 'oad'), request, handling.reference,
                                                 self.policy, 20, 22, 'allowed')
        self.access = ResolutionFrame(request, handling, handling, authorization, authorization)

    @staticmethod
    def proof(identity, content):
        reference = replace(ref('Fixture Proof Producer', identity),
                            digest='sha256:' + hashlib.sha256(content).hexdigest())
        return InlineMember(reference, content)

    def check(self, **changes):
        args = dict(selected_rule=self.rule, rule=self.rule, selected_projection=self.projection,
                    projection=self.projection, payloads=self.payloads, selected_retention=self.retention,
                    retention=self.retention, selected_export=self.export, export=self.export,
                    access=self.access, reader=self.reader, destination=self.destination, now=20)
        args.update(changes)
        return compare_redacted(**args)

    def assert_unresolved(self, result, reason):
        self.assertEqual((result.state, result.reason), ('unresolved', reason))
        self.assertEqual((result.original_verdict, result.original_reason), (None, None))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_permitted_minimum_proof_preserves_failed_original_after_erase(self):
        result = self.check()
        self.assertEqual((result.state, result.reason), ('revalidated', 'evidence-redaction-fixture-only'))
        self.assertEqual((result.original_verdict, result.original_reason), ('failed', 'required-check-failed'))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_erased_or_unavailable_source_cannot_imply_a_complete_proof(self):
        no_minimum = replace(self.rule, minimum_after_erasure=False)
        self.assert_unresolved(self.check(selected_rule=no_minimum, rule=no_minimum), 'evidence-redaction-retention')
        retained = replace(self.retention, source_state='retained')
        self.assertEqual(self.check(selected_rule=no_minimum, rule=no_minimum, retention=retained,
                                    selected_retention=retained).state, 'revalidated')
        for state in ('unavailable', 'unknown'):
            observation = replace(self.retention, source_state=state)
            self.assert_unresolved(self.check(retention=observation, selected_retention=observation),
                                   'evidence-redaction-retention')
        self.assert_unresolved(self.check(payloads=self.payloads[:1]), 'evidence-redaction-proof-closure')

    def test_rule_projection_original_verdict_and_source_are_exact(self):
        other_rule = replace(self.rule, reference=ref('Fixture Rule Authority', 'other-rule'))
        self.assert_unresolved(self.check(rule=other_rule), 'evidence-redaction-rule')
        for change in (
            {'rule': ref('Fixture Rule Authority', 'other-rule')},
            {'original': replace(self.original, verdict='passed')},
            {'original': replace(self.original, source_cut=ref('Fixture Source', 'other-cut'))},
        ):
            with self.subTest(change=change):
                projected = replace(self.projection, **change)
                self.assert_unresolved(self.check(projection=projected, selected_projection=projected),
                                       'evidence-redaction-binding')

    def test_new_outputs_and_read_observations_do_not_replace_selected_inputs(self):
        different = replace(self.projection, transformation=ref('Fixture Transformer', 'other-transform'))
        self.assert_unresolved(self.check(projection=different), 'evidence-redaction-selection')
        for policy in (replace(self.retention, proof_retention='denied'), replace(self.retention, observed_at=19),
                       replace(self.retention, source_cut=ref('Fixture Source', 'other-cut'))):
            self.assert_unresolved(self.check(retention=policy, selected_retention=policy), 'evidence-redaction-retention')
        for export in (replace(self.export, outcome='denied'), replace(self.export, observed_at=19),
                       replace(self.export, reader=ref('Lineage Authority', 'other-reader'))):
            self.assert_unresolved(self.check(export=export, selected_export=export), 'evidence-redaction-export')

    def test_retained_proof_requires_exact_references_order_and_bytes(self):
        first, second = self.payloads
        for payloads in ((second, first), (replace(first, content=b'changed'), second),
                         (replace(first, reference=ref('Fixture Proof Producer', 'other-verdict')), second)):
            self.assert_unresolved(self.check(payloads=payloads), 'evidence-redaction-proof-content')

    def test_digest_matching_proof_still_must_bind_the_original_verdict(self):
        changed = replace(self.original, verdict='passed')
        payloads = (self.proof('original-verdict', verdict_proof_bytes(changed)), self.payloads[1])
        proof = tuple(payload.reference for payload in payloads)
        rule = replace(self.rule, proof=proof, verdict_proof=proof[0])
        projection = replace(self.projection, proof=proof)
        self.assert_unresolved(self.check(selected_rule=rule, rule=rule, selected_projection=projection,
                                          projection=projection, payloads=payloads), 'evidence-redaction-verdict-proof')

    def test_export_eligibility_without_both_access_observations_cannot_expose_disposition(self):
        handling = replace(self.access.handling, outcome='denied')
        self.assert_unresolved(self.check(access=replace(self.access, handling=handling, selected_handling=handling)),
                               'verification-read-handling')
        authorization = replace(self.access.authorization, outcome='unresolved')
        access = replace(self.access, authorization=authorization, selected_authorization=authorization)
        self.assert_unresolved(self.check(access=access), 'verification-read-authorization')

    def test_original_nonpositive_dispositions_remain_visible_only_under_exact_policy(self):
        for verdict, reason in (('unresolved', 'unknown-effect'), ('prohibited-effect', 'forbidden-write')):
            with self.subTest(verdict=verdict):
                original = replace(self.original, verdict=verdict, reason=reason)
                payloads = (self.proof('original-verdict', verdict_proof_bytes(original)), self.payloads[1])
                proof = tuple(payload.reference for payload in payloads)
                rule = replace(self.rule, original=original, proof=proof, verdict_proof=proof[0])
                projection = replace(self.projection, original=original, proof=proof)
                result = self.check(selected_rule=rule, rule=rule, selected_projection=projection,
                                    projection=projection, payloads=payloads)
                self.assertEqual((result.state, result.original_verdict, result.original_reason),
                                 ('revalidated', verdict, reason))
                denied = replace(self.export, outcome='denied')
                result = self.check(selected_rule=rule, rule=rule, selected_projection=projection, projection=projection,
                                    selected_export=denied, export=denied)
                self.assert_unresolved(result, 'evidence-redaction-export')
