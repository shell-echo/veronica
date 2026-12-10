from contextlib import closing
from dataclasses import replace
import json
import sqlite3
import unittest
from unittest.mock import patch

from evidence_trust_r36.test_model import ref

from . import kernel_freeze_decision_store as freeze
from . import test_kernel_freeze_decision_store as fixture
from . import test_kernel_freeze_predecessors as predecessors


class FreezeRevocationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.FreezeDecisionStoreTest.setUpClass()

    def setUp(self):
        self.case = fixture.FreezeDecisionStoreTest()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.initial = self.case.fixture()
        self.receipt = self.case.store.commit(**self.initial)

    def revoke_options(self, *, now=21, expected=None, updates=None, outcome='allowed', purpose=freeze.REVOKE_PURPOSE):
        receipt = self.receipt
        policy = self.initial['proofs'].policy
        command = fixture.seal(freeze.RevokeCommand(
            ref(fixture.OWNER, 'revoke-command'), receipt.command.kernel, policy.scope, policy.authority, policy.actor,
            policy.reference, policy.support, 'revocation-one', 'revoke-one', 'withdraw-freeze',
            receipt.reference if expected is None else expected, now,
        ))
        command = fixture.seal(replace(command, **(updates or {})))
        observation = fixture.seal(freeze.FreezePolicyObservation(
            ref(fixture.OWNER, 'revoke-policy-head'), policy.reference, command.reference, now, now + 2, 'current',
        ))
        authorization = fixture.seal(freeze.FreezeAuthorization(
            ref(self.case.issuer.owner, 'revoke-action-permit'), self.case.issuer, command.reference, now, now + 2, outcome,
        ))
        proofs = freeze.DecisionProofs(
            policy, policy, self.case.frame(command, policy.reference, 'freeze-decision-policy',
                                            policy.authority, purpose=purpose, now=now),
            observation.reference, observation, self.case.frame(command, observation.reference,
                'freeze-decision-policy-current', policy.authority, purpose=purpose, now=now),
            authorization, authorization, self.case.frame(command, authorization.reference,
                'freeze-decision-authorization', authorization.issuer, purpose=purpose, now=now),
        )
        return dict(selected=command, observed=command, proofs=proofs, lineage=self.case.case.lineage,
                    now=now, verify=self.case.verify)

    def current_options(self, *, now=21, receipt_purpose=freeze.USE_PURPOSE, state='current', observation=None):
        receipt = self.receipt
        command = receipt.command
        policy = self.initial['proofs'].policy
        reader = ref('Fixture Consumer', 'kernel-reader')
        if observation is None:
            observation = fixture.seal(freeze.FreezePolicyObservation(
                ref(fixture.OWNER, 'current-use-policy-head'), policy.reference, command.reference, now, now + 2, state,
            ))
        policy_frame = self.case.frame(command, observation.reference, 'freeze-decision-policy-current',
                                      policy.authority, purpose=freeze.USE_PURPOSE, now=now, reader=reader)
        receipt_frame = self.case.frame(command, receipt.reference, 'freeze-decision-current', command.authority,
                                       purpose=receipt_purpose, now=now, reader=reader)
        proof = freeze.CurrentUseProofs(policy, observation.reference, observation, policy_frame, receipt_frame)
        args = {key: self.initial[key] for key in (
            'gate', 'selected_kernel', 'kernel', 'inputs', 'freeze_result', 'lineage', 'root', 'verify',
        )}
        args.update(command=command, expected=receipt.reference, proofs=proof, reader=reader, now=now)
        return args

    def test_revocation_stops_new_use_and_preserves_exact_history_after_reopen(self):
        args = self.current_options()
        self.assertEqual(self.case.store.read_current(**args), self.receipt)
        revoke = self.revoke_options()
        revoked = self.case.store.revoke(**revoke)
        after = self.case.open_store()
        with self.assertRaisesRegex(ValueError, 'freeze-current-head'):
            after.read_current(**args)
        with self.assertRaisesRegex(ValueError, 'freeze-revocation-already-recorded'):
            after.revoke(**revoke)
        self.assertEqual(after.recover(**self.case.recovery_options(self.receipt)),
                         replace(self.receipt, historical=True))
        head, count, messages = self.case.journal()
        self.assertEqual((head, count), ((2, revoked.reference.digest), 2))
        self.assertEqual(messages, [(self.receipt.publication,), (revoked.publication,)])
        invalidation = json.loads(revoked.publication)
        self.assertEqual((invalidation['kind'], invalidation['decision']['digest'], invalidation['activations']),
                         ('kernel-freeze-decision-revoked', self.receipt.reference.digest, []))

    def test_current_use_rechecks_gate_policy_read_context_and_expiry(self):
        for args, reason in (
            (self.current_options(state='revoked'), 'freeze-decision-policy-current'),
            (self.current_options(receipt_purpose=freeze.HISTORY_PURPOSE), 'freeze-decision-proof-context'),
            (self.current_options(now=self.receipt.command.expires_at), 'freeze-current-validity'),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.case.store.read_current(**args)
        args = self.current_options()
        args['inputs'] = self.case.case.compose(args['kernel'], now=21, read_purpose='kernel-freeze-decision-use',
                                              result_suffix='-first', change_slot=5, state='revoked')
        with self.assertRaisesRegex(ValueError, 'freeze-predecessor-current-passed'):
            self.case.store.read_current(**args)
        self.assertEqual(self.case.journal()[1], 1)

    def test_current_read_proof_required_before_exposing_head_status(self):
        args = self.current_options(receipt_purpose=freeze.HISTORY_PURPOSE)
        with self.assertRaisesRegex(ValueError, 'freeze-decision-proof-context'):
            self.case.store.read_current(**args)
        self.case.store.revoke(**self.revoke_options())
        with self.assertRaisesRegex(ValueError, 'freeze-decision-proof-context'):
            self.case.open_store().read_current(**args)

    def test_current_policy_observation_cannot_reuse_committed_version_with_changed_digest(self):
        original = self.initial['proofs'].policy_observation
        changed = fixture.seal(replace(original, expires_at=original.expires_at + 1))
        with self.assertRaisesRegex(ValueError, 'freeze-current-version-conflict'):
            self.case.store.read_current(**self.current_options(observation=changed))
        new_version = fixture.seal(replace(changed, reference=replace(changed.reference, revision='2')))
        self.assertEqual(self.case.store.read_current(**self.current_options(observation=new_version)), self.receipt)

    def test_refrozen_current_use_checks_policy_observation_versions_from_older_events(self):
        first_observation = self.initial['proofs'].policy_observation.reference
        original = self.initial['kernel']
        revoked = self.case.store.revoke(**self.revoke_options())
        successor = predecessors.seal(replace(original, reference=replace(original.reference, revision='2'),
                                              supported_predecessor=original.reference))
        self.initial = self.case.fixture(successor, request='new-freeze', expected=revoked.reference)
        self.receipt = self.case.store.commit(**self.initial)
        current = self.current_options()['proofs'].policy_observation
        conflicting = fixture.seal(replace(current, reference=first_observation))
        with self.assertRaisesRegex(ValueError, 'freeze-current-version-conflict'):
            self.case.store.read_current(**self.current_options(observation=conflicting))
        new_version = fixture.seal(replace(current, reference=replace(first_observation, revision='2')))
        self.assertEqual(self.case.store.read_current(**self.current_options(observation=new_version)), self.receipt)

    def test_revocation_requires_exact_current_head_and_separate_action_permit(self):
        for args, reason in (
            (self.revoke_options(expected=ref(fixture.OWNER, 'other-decision')), 'freeze-decision-expected-head'),
            (self.revoke_options(outcome='denied'), 'freeze-decision-authorization-selection'),
            (self.revoke_options(purpose=freeze.ISSUE_PURPOSE), 'freeze-decision-proof-context'),
            (self.revoke_options(updates={'kernel': ref('BP05 Kernel baseline authority', 'other-kernel')}),
             'freeze-revocation-current-decision'),
            (self.revoke_options(now=20), 'freeze-decision-time-regression'),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.case.store.revoke(**args)
        self.assertEqual(self.case.journal()[1], 1)

    def test_revocation_rollback_keeps_current_use_and_exact_original_intent(self):
        before = self.case.journal()
        with closing(sqlite3.connect(self.case.path)) as db, db:
            db.execute("""CREATE TRIGGER reject_revocation_publish AFTER INSERT ON outbox
                          WHEN NEW.sequence = 2 BEGIN SELECT RAISE(ABORT, 'publish-failed'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'publish-failed'):
            self.case.store.revoke(**self.revoke_options())
        self.assertEqual(self.case.journal(), before)
        self.assertEqual(self.case.open_store().read_current(**self.current_options()), self.receipt)

    def test_current_use_and_revocation_share_the_local_write_sequence(self):
        args = self.current_options()
        original_verify = args['verify']
        observed_lock = []

        def verify(*fields):
            if fields[0].purpose == freeze.USE_PURPOSE and not observed_lock:
                with closing(sqlite3.connect(self.case.path, timeout=0, isolation_level=None)) as other:
                    with self.assertRaisesRegex(sqlite3.OperationalError, 'locked'):
                        other.execute('BEGIN IMMEDIATE')
                observed_lock.append(True)
            return original_verify(*fields)

        args['verify'] = verify
        self.assertEqual(self.case.store.read_current(**args), self.receipt)
        self.assertEqual(observed_lock, [True])
        self.case.store.revoke(**self.revoke_options())
        with self.assertRaisesRegex(ValueError, 'freeze-current-head'):
            self.case.store.read_current(**self.current_options())

    def test_refreeze_requires_revocation_predecessor_and_new_kernel(self):
        revoked = self.case.store.revoke(**self.revoke_options())
        original = self.initial['kernel']
        successor = predecessors.seal(replace(original, reference=replace(original.reference, revision='2'),
                                              supported_predecessor=original.reference))
        for args, reason in (
            (self.case.fixture(successor, request='stale-freeze', expected=self.receipt.reference),
             'freeze-decision-expected-head'),
            (self.case.fixture(original, request='same-kernel', expected=revoked.reference),
             'freeze-decision-identity-claimed'),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.case.store.commit(**args)
        second = self.case.store.commit(**self.case.fixture(successor, request='new-freeze', expected=revoked.reference))
        self.assertEqual(self.case.journal()[0], (3, second.reference.digest))
        with self.assertRaisesRegex(ValueError, 'freeze-current-head'):
            self.case.store.read_current(**self.current_options())

    def test_full_freeze_capacity_keeps_one_revocation_slot(self):
        original = self.initial['kernel']
        successor = predecessors.seal(replace(original, reference=replace(original.reference, revision='2'),
                                              supported_predecessor=original.reference))
        with patch.object(freeze, 'MAX_EVENTS', 1):
            with self.assertRaisesRegex(ValueError, 'freeze-decision-history-count'):
                self.case.store.commit(**self.case.fixture(successor, request='too-many', expected=self.receipt.reference))
            revoked = self.case.store.revoke(**self.revoke_options())
            self.assertEqual(self.case.journal()[0], (2, revoked.reference.digest))
            self.case.open_store()

    def test_revocation_rejects_frame_version_conflict_with_history(self):
        committed_ref = self.initial['proofs'].policy_observation.reference
        conflicting_ref = replace(committed_ref, digest='sha256:' + 'f' * 64)
        revoke = self.revoke_options()
        bad_frame = fixture.with_request_ref(revoke['proofs'].policy_observation_frame, conflicting_ref)
        revoke['proofs'] = replace(revoke['proofs'], policy_observation_frame=bad_frame)
        with self.assertRaisesRegex(ValueError, 'freeze-revocation-version-conflict'):
            self.case.store.revoke(**revoke)
        valid_frame = fixture.with_request_ref(revoke['proofs'].policy_observation_frame,
                                               replace(conflicting_ref, revision='2'))
        revoke['proofs'] = replace(revoke['proofs'], policy_observation_frame=valid_frame)
        revoked = self.case.store.revoke(**revoke)
        self.assertEqual(self.case.journal()[0], (2, revoked.reference.digest))
