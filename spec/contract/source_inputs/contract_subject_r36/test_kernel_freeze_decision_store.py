from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import hmac
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Evaluation
from evidence_trust_r36.test_model import ref

from . import test_kernel_freeze_predecessors as predecessors
from .kernel_freeze_decision_store import (
    DecisionProofs, FreezeAuthorization, FreezeCommand, FreezeDecisionStore, FreezePolicy, FreezePolicyObservation,
    REVOKE_PURPOSE, USE_PURPOSE, content_digest,
)
from .test_subject import REPO


OWNER = 'BP05 Kernel Freeze Authority'
ISSUE = 'kernel-freeze-decision-issuance'
HISTORY = 'kernel-freeze-decision-history'


def seal(record):
    return predecessors.seal(record, content_digest)


def with_request_ref(frame, reference):
    request = replace(frame.request, reference=reference)
    handling = replace(frame.handling, request=request)
    authorization = replace(frame.authorization, request=request)
    return replace(frame, request=request, handling=handling, selected_handling=handling,
                   authorization=authorization, selected_authorization=authorization)


class FreezeDecisionStoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        predecessors.FreezePredecessorTest.setUpClass()

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'freeze.sqlite3'
        self.authority = ref(OWNER, 'decision-reader')
        self.scope = ref(OWNER, 'platform-freeze-scope')
        self.actor = ref('Actor Authority', 'freeze-operator')
        self.issuer = ref('BP03 Authorization Authority', 'freeze-permit-issuer')
        self.store = self.open_store(create=True)
        self.case = predecessors.FreezePredecessorTest()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def open_store(self, *, create=False):
        return FreezeDecisionStore(self.path, scope=self.scope, authority=self.authority, create=create)

    def frame(self, command, artifact, artifact_class, issuer, *, purpose=ISSUE, now=21, reader=None):
        proof = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(proof.doCleanups)
        proof.evaluation = Evaluation(command.policy, command.kernel, command.reference, purpose)
        proof.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        proof.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        proof.reader = self.authority if reader is None else reader
        proof.lineage = self.case.lineage
        proof.secrets, proof.store_by_class = {}, {}
        proof.policy_for = lambda kind, signer: self.case.policy_for(proof, purpose, kind, signer, None)
        frame = proof.frame(artifact_class, artifact, command.reference, issuer)
        request = replace(frame.request, purpose=purpose,
                          reference=ref(frame.request.reference.owner, f'{artifact_class}-read'))
        handling = replace(frame.handling, request=request, observed_at=now, expires_at=now + 2,
                           reference=ref(frame.handling.reference.owner, f'{artifact_class}-handling'))
        authorization = replace(frame.authorization, request=request, handling=handling.reference,
                                observed_at=now, expires_at=now + 2,
                                reference=ref(frame.authorization.reference.owner, f'{artifact_class}-authorization'))
        cut = replace(frame.cut, observed_at=now, expires_at=now + 2)
        self.case.keys[(frame.policy.scope, frame.policy.key)] = proof.secrets[frame.policy.key]
        return replace(frame, request=request, cut=cut, handling=handling, selected_handling=handling,
                       authorization=authorization, selected_authorization=authorization)

    def verify(self, request, handling, authorization, method, key, verification, message, tag):
        if request.purpose in (ISSUE, HISTORY, REVOKE_PURPOSE, USE_PURPOSE):
            # The synthetic proof uses the same selected policy/verifier as CT561.
            secret = self.case.keys[(request.evidence.scope, key)]
            return hmac.compare_digest(hmac.digest(secret, message, 'sha256'), tag)
        return self.case.verify(request, handling, authorization, method, key, verification, message, tag)

    def fixture(self, kernel=None, *, request='first', expected=None, expires=23, command_updates=None,
                authorization_updates=None, policy_updates=None, observation_updates=None, result_request=None):
        kernel = self.case.first_kernel() if kernel is None else kernel
        result_request = request if result_request is None else result_request
        sources, final, binding = self.case.decision_case(kernel, result_suffix='-' + result_request)
        binding = predecessors.seal(replace(binding, reference=ref(OWNER, 'binding-' + request)))
        policy = seal(FreezePolicy(
            ref(OWNER, 'support-policy'), self.authority, self.scope, self.actor, self.issuer,
            kernel.support_policy, 20, 30,
        ))
        policy = seal(replace(policy, **(policy_updates or {})))
        command = FreezeCommand(ref(OWNER, 'command-' + request), binding, self.scope, self.authority, self.actor,
                                policy.reference, kernel.support_policy, 'decision-' + request,
                                request, 'selected-kernel-eligible', expected, 21, expires)
        command = seal(replace(command, **(command_updates or {})))
        authorization = FreezeAuthorization(ref(self.issuer.owner, 'permit-' + request),
                                            self.issuer, command.reference, 21, 22, 'allowed')
        authorization = seal(replace(authorization, **(authorization_updates or {})))
        observation = FreezePolicyObservation(
            ref(OWNER, 'policy-head-' + request), policy.reference, command.reference, 21, 22, 'current',
        )
        observation = seal(replace(observation, **(observation_updates or {})))
        policy_frame = self.frame(command, policy.reference, 'freeze-decision-policy', policy.authority)
        observation_frame = self.frame(command, observation.reference, 'freeze-decision-policy-current', policy.authority)
        auth_frame = self.frame(command, authorization.reference, 'freeze-decision-authorization', authorization.issuer)
        proofs = DecisionProofs(policy, policy, policy_frame, observation.reference, observation, observation_frame,
                                authorization, authorization, auth_frame)
        return dict(selected=command, observed=command, proofs=proofs, gate=self.case.freeze, selected_kernel=kernel,
                    kernel=kernel, inputs=sources, freeze_result=final, lineage=self.case.lineage, now=21,
                    root=REPO, verify=self.verify)

    def journal(self):
        with closing(sqlite3.connect(self.path)) as db:
            return (
                db.execute('SELECT event_count, head FROM binding').fetchone(),
                db.execute('SELECT count(*) FROM events').fetchone()[0],
                db.execute('SELECT message FROM outbox ORDER BY sequence').fetchall(),
            )

    def recovery_options(self, receipt, *, now=26):
        command = receipt.command
        reader = ref('Fixture Auditor', 'history-reader')
        frame = self.frame(command, receipt.reference, 'freeze-decision-history', command.authority,
                           purpose=HISTORY, now=now, reader=reader)
        return dict(command=command, expected=receipt.reference, frame=frame, reader=reader,
                    lineage=self.case.lineage, now=now, verify=self.verify)

    def test_durable_commit_and_cold_protected_recovery(self):
        case = self.fixture()
        receipt = self.store.commit(**case)
        self.assertEqual((receipt.outcome, receipt.activations, receipt.historical), ('frozen', (), False))
        self.assertFalse(receipt.domain_operation_granted)
        head, count, publication = self.journal()
        self.assertEqual((head, count, publication), ((1, receipt.reference.digest), 1, [(receipt.publication,)]))
        message = json.loads(receipt.publication)
        self.assertEqual(message['decision']['digest'], receipt.reference.digest)
        self.assertEqual(message['activations'], [])
        with self.assertRaisesRegex(ValueError, 'freeze-decision-use-history-read'):
            self.store.commit(**case)
        recovered = self.open_store().recover(**self.recovery_options(receipt))
        self.assertEqual(recovered, replace(receipt, historical=True))
        self.assertEqual(receipt.policy_observation, case['proofs'].policy_observation.reference)
        with self.assertRaisesRegex(ValueError, 'freeze-decision-recovery-time'):
            self.open_store().recover(**self.recovery_options(receipt, now=20))
        self.assertEqual(self.journal(), (head, count, publication))

    def test_changed_request_payload_and_missing_history_proof(self):
        receipt = self.store.commit(**self.fixture())
        changed = self.fixture(command_updates={'reason': 'different-reason'})
        with self.assertRaisesRegex(ValueError, 'freeze-decision-request-conflict'):
            self.store.commit(**changed)
        options = self.recovery_options(receipt)
        options['frame'] = replace(options['frame'], tag=b'\x00' * 32)
        with self.assertRaisesRegex(ValueError, 'evidence-proof-unverified'):
            self.open_store().recover(**options)
        self.assertEqual(self.journal()[1], 1)

    def test_exact_head_and_predecessor_kernel_required_for_replacement(self):
        initial = self.fixture()
        first = self.store.commit(**initial)
        kernel = predecessors.seal(replace(
            initial['kernel'], reference=replace(initial['kernel'].reference, revision='2'),
            supported_predecessor=initial['kernel'].reference,
        ))
        other_chain = predecessors.seal(replace(
            self.case.kernel, reference=replace(self.case.kernel.reference, revision='3'),
        ))
        for options, reason in (
            (dict(kernel=kernel, request='no-head'), 'freeze-decision-expected-head'),
            (dict(request='same-kernel', expected=first.reference), 'freeze-decision-identity-claimed'),
            (dict(kernel=other_chain, request='other-chain', expected=first.reference),
             'freeze-decision-predecessor-kernel'),
            (dict(kernel=kernel, request='reused-command', expected=first.reference,
                  command_updates={'reference': first.command.reference}),
             'freeze-decision-identity-claimed'),
            (dict(kernel=kernel, request='different-results', expected=first.reference, result_request='first'),
             'freeze-decision-history-reference-conflict'),
        ):
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(ValueError, reason):
                    self.store.commit(**self.fixture(**options))
        second = self.store.commit(**self.fixture(kernel, request='second', expected=first.reference))
        self.assertEqual(self.journal()[0], (2, second.reference.digest))
        self.assertEqual(self.open_store().recover(**self.recovery_options(first)), replace(first, historical=True))

    def test_replacement_and_recovery_reject_frame_version_conflicts_with_history(self):
        initial = self.fixture()
        first = self.store.commit(**initial)
        committed_ref = initial['proofs'].policy_observation.reference
        conflicting_ref = replace(committed_ref, digest='sha256:' + 'e' * 64)
        successor = predecessors.seal(replace(
            initial['kernel'], reference=replace(initial['kernel'].reference, revision='2'),
            supported_predecessor=initial['kernel'].reference,
        ))
        replacement = self.fixture(successor, request='second', expected=first.reference)
        bad_commit_frame = with_request_ref(replacement['proofs'].policy_observation_frame, conflicting_ref)
        replacement['proofs'] = replace(replacement['proofs'], policy_observation_frame=bad_commit_frame)
        with self.assertRaisesRegex(ValueError, 'freeze-decision-version-conflict'):
            self.store.commit(**replacement)

        recovery = self.recovery_options(first)
        recovery['frame'] = with_request_ref(recovery['frame'], conflicting_ref)
        with self.assertRaisesRegex(ValueError, 'freeze-decision-version-conflict'):
            self.open_store().recover(**recovery)
        valid_ref = replace(conflicting_ref, revision='2')
        recovery['frame'] = with_request_ref(recovery['frame'], valid_ref)
        self.assertEqual(self.open_store().recover(**recovery), replace(first, historical=True))
        self.assertEqual(self.journal()[1], 1)

    def test_unverified_action_policy_or_gate_leaves_store_empty(self):
        for overrides, reason in (
            ({'authorization_updates': {'outcome': 'denied'}}, 'freeze-decision-authorization-selection'),
            ({'authorization_updates': {'command': ref(OWNER, 'other-command')}},
             'freeze-decision-authorization-selection'),
            ({'policy_updates': {'expires_at': 22}}, 'freeze-decision-policy-context'),
            ({'command_updates': {'actor': ref('Actor Authority', 'other-actor')}}, 'freeze-decision-policy-context'),
            ({'expires': 25}, 'freeze-decision-result-expiry'),
            ({'command_updates': {'decision_identity': 'current'}}, 'freeze-decision-command-selection'),
            ({'command_updates': {'decision_identity': 'latest'}}, 'freeze-decision-command-selection'),
            ({'observation_updates': {'state': 'revoked'}}, 'freeze-decision-policy-current'),
            ({'observation_updates': {'state': 'unknown'}}, 'freeze-decision-policy-current'),
            ({'observation_updates': {'observed_at': 20}}, 'freeze-decision-policy-current'),
        ):
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(ValueError, reason):
                    self.store.commit(**self.fixture(**overrides))
        case = self.fixture()
        case['inputs'] = case['inputs'][:-1]
        with self.assertRaisesRegex(ValueError, 'freeze-predecessor-count'):
            self.store.commit(**case)
        self.assertEqual(self.journal(), ((0, None), 0, []))

    def test_sqlite_failure_after_each_write_rolls_back_all_members(self):
        case = self.fixture()
        for table, action in (('events', 'INSERT'), ('binding', 'UPDATE'), ('outbox', 'INSERT')):
            with self.subTest(table=table):
                with closing(sqlite3.connect(self.path)) as db, db:
                    db.execute(f'''CREATE TRIGGER inject_failure AFTER {action} ON {table}
                                   BEGIN SELECT RAISE(ABORT, 'injected-failure'); END''')
                try:
                    with self.assertRaisesRegex(sqlite3.IntegrityError, 'injected-failure'):
                        self.store.commit(**case)
                    self.assertEqual(self.journal(), ((0, None), 0, []))
                finally:
                    with closing(sqlite3.connect(self.path)) as db, db:
                        db.execute('DROP TRIGGER inject_failure')
        self.assertEqual(self.store.commit(**case).outcome, 'frozen')

    def test_decision_and_proofs_need_distinct_consistent_references(self):
        used_identity = ref(OWNER, 'decision-first')
        case = self.fixture(policy_updates={'reference': used_identity})
        with self.assertRaisesRegex(ValueError, 'freeze-decision-output-identity-conflict'):
            self.store.commit(**case)

        case = self.fixture(observation_updates={'reference': ref(OWNER, 'support-policy')})
        self.assertEqual(case['proofs'].policy.reference.identity,
                         case['proofs'].policy_observation.reference.identity)
        self.assertNotEqual(case['proofs'].policy.reference.digest,
                            case['proofs'].policy_observation.reference.digest)
        with self.assertRaisesRegex(ValueError, 'freeze-decision-version-conflict'):
            self.store.commit(**case)
        kernel = self.case.first_kernel()
        actor = replace(kernel.environment_classes, digest='sha256:' + 'a' * 64)
        self.assertNotEqual(actor.digest, kernel.environment_classes.digest)
        case = self.fixture(kernel, command_updates={'actor': actor}, policy_updates={'actor': actor})
        with self.assertRaisesRegex(ValueError, 'freeze-decision-version-conflict'):
            self.store.commit(**case)
        case = self.fixture()
        frame = with_request_ref(case['proofs'].policy_frame, used_identity)
        case['proofs'] = replace(case['proofs'], policy_frame=frame)
        with self.assertRaisesRegex(ValueError, 'freeze-decision-output-identity-conflict'):
            self.store.commit(**case)
        self.assertEqual(self.journal(), ((0, None), 0, []))

    def test_shared_request_ref_requires_the_same_read_in_both_proof_groups(self):
        case = self.fixture()
        proofs = case['proofs']
        frame = proofs.policy_observation_frame
        for reference in (proofs.policy_frame.request.reference, case['inputs'][0].result_frame.request.reference):
            with self.subTest(reference=reference):
                case['proofs'] = replace(proofs, policy_observation_frame=with_request_ref(frame, reference))
                with self.assertRaisesRegex(ValueError, 'freeze-decision-record-conflict'):
                    self.store.commit(**case)
        self.assertEqual(self.journal(), ((0, None), 0, []))

    def test_independent_connections_compete_for_expected_absence(self):
        barrier = Barrier(2)

        def contend(request):
            fixture = FreezeDecisionStoreTest()
            fixture.setUp()
            try:
                case = fixture.fixture(request=request)
                store = FreezeDecisionStore(self.path, scope=self.scope, authority=self.authority)
                barrier.wait(timeout=10)
                try:
                    return store.commit(**case).outcome
                except ValueError as error:
                    return str(error)
            finally:
                fixture.doCleanups()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(contend, ('candidate-a', 'candidate-b')))
        self.assertCountEqual(results, ('frozen', 'freeze-decision-expected-head'))
        self.assertEqual(self.journal()[1], 1)


if __name__ == '__main__':
    unittest.main()
