from dataclasses import replace
import unittest
from unittest.mock import Mock

from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.model import Evidence
from evidence_trust_r36.policy_store import Change
from evidence_trust_r36.test_model import ref

from . import test_dependency_lock_result_store, test_gate_applicability, test_gate_definition, test_gate_policy
from .dependency_lock_predecessor import (
    BaselineBinding, UseObservation, PURPOSE, _consistent_versions, compare_current_lock, content_digest,
)
from .gate_definition import SelectedRules
from .test_subject import REPO


def seal(value):
    return replace(value, reference=replace(value.reference, digest=content_digest(value)))


class LockPredecessorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_dependency_lock_result_store.LockResultHistory.setUpClass()

    def setUp(self):
        self.history = test_dependency_lock_result_store.LockResultHistory()
        self.history.setUp()
        self.addCleanup(self.history.doCleanups)
        self.options = self.history.prepare('first')
        self.receipt = self.history.store.record(**self.options)
        self.candidate = self.receipt.change.candidate
        self.gate = self.options['gate']
        self.reader = ref('Fixture baseline result authority', 'baseline-issuer')
        self.lineage = self.options['lineage']
        definition = test_gate_definition.GateDefinitionTest().definition('ApplicationBaselineGate')
        rules = replace(definition.rules, result_issuer=self.reader)
        definition = test_gate_definition.seal(replace(definition, rules=rules))
        self.baseline_gate = replace(self.gate, definition=definition, selected=definition,
                                     rules=SelectedRules(definition.gate, definition.contract, rules))
        self.baseline = seal(BaselineBinding(ref('Application baseline authority', 'baseline'),
                                             definition.contract, self.candidate.subject))
        self.use = seal(UseObservation(
            ref(self.candidate.issuer.owner, 'baseline-use'), self.candidate.issuer, definition.reference,
            self.baseline.reference, self.baseline.lock, self.candidate.reference, self.receipt.checkpoint,
            self.reader, self.lineage, 'authorized-current', 21, 22,
        ))
        self.verifiers = {}
        self.applicability = replace(self.options['applicability'],
                                     frames=self.refresh(self.options['applicability'].frames, 'historical-applicability'))
        self.policy = replace(self.options['policy'], frames=self.refresh(self.options['policy'].frames, 'historical-policy'))
        self.evidence = replace(self.options['evidence'], frames=self.refresh(self.options['evidence'].frames, 'lock-evidence'))
        predecessor = self.options['predecessor']
        frames = self.refresh(predecessor.evidence.frames, 'contract-evidence')
        use = replace(predecessor.observed, reader=self.reader, observed_at=21, expires_at=22,
                      access=tuple((frame.request.reference, frame.handling.reference, frame.authorization.reference)
                                   for frame in frames))
        issuer = replace(predecessor.issuer, observed_at=21, expires_at=22)
        self.predecessor = replace(predecessor, selected=use, observed=use, selected_issuer=issuer, issuer=issuer,
                                   evidence=replace(predecessor.evidence, frames=frames))
        self.current_applicability = self.applicability_at()
        self.current_policy = self.policy_at()
        self.issuer_frame = self.issuer_proof(self.use)

    def frames(self, records, label, *, now=21):
        trust = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(trust.doCleanups)
        trust.reader, trust.lineage = self.reader, self.lineage
        trust.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        trust.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        trust.store_by_class, trust.secrets = {}, {}
        frames = []
        for index, (evidence, purpose) in enumerate(records):
            trust.evaluation = Evaluation(evidence.definition, evidence.subject, evidence.execution, evidence.scope)
            frame = trust.frame(evidence.artifact_class, evidence.artifact, evidence.execution, evidence.issuer)
            identity = f'{label}-{index}'
            request = replace(frame.request, reference=ref('Fixture Runner', identity), purpose=purpose)
            handling = replace(frame.handling, request=request, observed_at=now, expires_at=now + 1,
                               reference=ref('Data Handling Authority', identity))
            authorization = replace(frame.authorization, request=request, handling=handling.reference,
                                    observed_at=now, expires_at=now + 1, reference=ref('BP03 Authorization Authority', identity))
            frame = replace(frame, request=request, cut=replace(frame.cut, observed_at=now, expires_at=now + 1),
                            handling=handling, selected_handling=handling, authorization=authorization,
                            selected_authorization=authorization)
            frames.append(frame)
            self.verifiers[request] = trust.verify
        trust.frames = tuple(frames)
        return trust.frames

    def refresh(self, frames, label):
        return self.frames(tuple((frame.selected_evidence, frame.request.purpose) for frame in frames), label)

    def applicability_at(self, *, changes=None, cut_changes=None, same_version=False):
        earlier = self.applicability.observed
        prior_cut = self.applicability.rule_cut
        decision = test_gate_applicability.seal(replace(earlier,
            reference=earlier.reference if same_version else ref(earlier.issuer.owner, 'current-decision'),
            observed_at=21, expires_at=30, **(changes or {})))
        cut = test_gate_applicability.seal(replace(prior_cut,
            reference=ref(prior_cut.issuer.owner, 'current-rule'), observed_at=21, expires_at=30, **(cut_changes or {})))
        records = tuple((Evidence(record.reference, kind, record.issuer, decision.definition, decision.subject.reference,
                                  decision.reference, decision.scope), 'gate-applicability-use')
                        for record, kind in ((decision, 'gate-applicability'), (cut, 'gate-rule-observation')))
        return replace(self.applicability, selected=decision, observed=decision, rule_cut=cut,
                       frames=self.frames(records, 'current-applicability'))

    def policy_at(self, **changes):
        original = self.policy.observed
        current = test_gate_policy.seal(replace(original.current, reference=ref(original.current.issuer.owner, 'new-current'),
                                               observed_at=21, expires_at=30, **changes))
        use = replace(original, current=current)
        execution = use.execution
        records = tuple((Evidence(observation.reference, 'gate-policy-observation', observation.issuer,
                                  execution.definition, execution.subject, execution.reference, execution.scope),
                         'gate-policy-use') for observation in (use.selection, use.current))
        return replace(self.policy, selected=use, observed=use, frames=self.frames(records, 'new-policy'))

    def issuer_proof(self, use):
        evidence = Evidence(use.reference, 'lock-result-use', use.issuer, use.definition, use.baseline,
                            self.candidate.assessment, self.policy.observed.execution.scope)
        return self.frames(((evidence, PURPOSE),), 'issuer')[0]

    def check(self, reason='lock-predecessor-fixture-only', **changes):
        def verify(*args):
            return self.verifiers[args[0]](*args)

        args = dict(store=self.history.store, baseline_gate=self.baseline_gate, selected_baseline=self.baseline,
                    baseline=self.baseline, selected=self.use, observed=self.use, gate=self.gate,
                    applicability=self.applicability, policy=self.policy, predecessor=self.predecessor,
                    evidence=self.evidence, current_applicability=self.current_applicability,
                    current_policy=self.current_policy, issuer_frame=self.issuer_frame, producer=self.options['producer'],
                    now=21, root=REPO, verify=Mock(side_effect=verify))
        args.update(changes)
        result = compare_current_lock(**args)
        self.assertEqual((result.state, result.reason),
                         ('revalidated' if reason == 'lock-predecessor-fixture-only' else 'unresolved', reason))
        self.assertFalse(result.gate_passed or result.domain_operation_granted)
        return args['verify']

    def test_later_tick_revalidates_immutable_result_and_independent_current_inputs(self):
        self.assertNotEqual(self.reader, self.candidate.issuer)
        self.assertEqual(self.receipt.change.observed_at, 20)
        verifier = self.check()
        self.assertEqual(verifier.call_count, 24)
        self.assertTrue(all(call.args[0].reader == self.reader for call in verifier.call_args_list))
        self.assertEqual(self.history.read(self.receipt, now=21), self.receipt)

    def test_baseline_lock_and_exact_issuer_are_bound(self):
        other_lock = ref(self.baseline.lock.owner, 'other-lock')
        baseline = seal(replace(self.baseline, lock=other_lock))
        use = seal(replace(self.use, baseline=baseline.reference, lock=other_lock))
        self.check('lock-predecessor-result-binding', selected_baseline=baseline, baseline=baseline,
                   selected=use, observed=use).assert_not_called()
        use = seal(replace(self.use, reader=ref(self.reader.owner, 'other-reader')))
        self.check('lock-predecessor-baseline-binding', selected=use, observed=use).assert_not_called()
        use = seal(replace(self.use, issuer=ref(self.candidate.issuer.owner, 'other-issuer')))
        self.check('lock-predecessor-result-binding', selected=use, observed=use).assert_not_called()

    def test_replayed_historical_current_observations_and_nonpositive_sources_stop(self):
        self.check('gate-applicability-current', current_applicability=self.applicability)
        self.check('gate-policy-order-or-validity', current_policy=self.policy)
        self.check('gate-applicability-source-unresolved', current_applicability=self.applicability_at(changes={'outcome': 'unresolved'}))
        self.check('gate-applicability-current', current_applicability=self.applicability_at(cut_changes={'disposition': 'revoked'}))
        self.check('gate-policy-source-current', current_policy=self.policy_at(disposition='revoked'))

    def test_source_same_version_conflict_and_scope_drift_are_rejected(self):
        self.check('lock-predecessor-version-conflict', current_applicability=self.applicability_at(same_version=True))
        self.check('lock-predecessor-applicability-drift', current_applicability=self.applicability_at(changes={'scope': 'other'}))

    def test_definition_revisions_are_immutable_across_the_composition(self):
        references = (self.baseline_gate.definition.reference, self.candidate.definition,
                      self.predecessor.observed.definition)
        self.assertTrue(_consistent_versions(references))
        self.assertTrue(_consistent_versions((*references, references[0])))
        for reference in references:
            self.assertFalse(_consistent_versions((*references, replace(reference, digest='sha256:' + 'f' * 64))))

    def test_issuer_proof_binds_current_observation_and_exact_read(self):
        use = seal(replace(self.use, expires_at=23))
        self.check('lock-predecessor-issuer-proof', selected=use, observed=use)
        self.check('evidence-proof-unverified', issuer_frame=replace(self.issuer_frame, tag=bytes(32)))

    def test_historical_proof_must_have_current_access_and_exact_bytes(self):
        first, *rest = self.applicability.frames
        stale = replace(first.handling, observed_at=20)
        self.check('verification-read-handling', applicability=replace(self.applicability,
                   frames=(replace(first, handling=stale, selected_handling=stale), *rest)))
        self.check('evidence-member-integrity', evidence=replace(self.evidence, payloads=(
            replace(self.evidence.payloads[0], content=b'wrong'), *self.evidence.payloads[1:])))

    def test_revocation_of_lock_while_checking_sources_stops_consumption(self):
        original = self.verifiers[self.issuer_frame.request]

        def verify(*args):
            self.history.revoke(self.receipt)
            return original(*args)

        self.verifiers[self.issuer_frame.request] = verify
        self.check('lock-predecessor-local-changed')
        self.assertTrue(self.history.store.recover(request='first', expected_checkpoint=self.receipt.checkpoint).historical)
        self.check('lock-predecessor-local-current').assert_not_called()

    def test_revocation_of_original_contract_result_stops_consumption(self):
        original = self.verifiers[self.issuer_frame.request]
        case = self.history.fixture.case

        def verify(*args):
            case.history.revoke(case.history.revocation(case.receipt))
            return original(*args)

        self.verifiers[self.issuer_frame.request] = verify
        self.check('lock-predecessor-local-changed')
        self.assertEqual(self.history.read(self.receipt, now=21), self.receipt)
        self.check('artifact-predecessor-local-current')

    def test_trust_revocation_during_current_source_verification_is_detected(self):
        original = self.verifiers[self.issuer_frame.request]
        frame = self.applicability.frames[0]

        def verify(*args):
            change = Change('revoke-proof', 'revoke', frame.policy, frame.request.checkpoint, 21,
                            ref('BP05 Evidence Trust Authority', 'policy-actor'),
                            ref('Fixture Authorization', 'revoke-permit'), frame.policy.bp03_policy,
                            ref('BP05 Evidence Trust Authority', 'revocation-reason'))
            frame.store.apply(selected=change, observed=change)
            return original(*args)

        self.verifiers[self.issuer_frame.request] = verify
        self.check('lock-predecessor-trust-changed')
