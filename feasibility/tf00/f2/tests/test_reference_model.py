from __future__ import annotations

import hashlib
import sys
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reference_model import (
    ConsumerFault,
    DispatchDisposition,
    DispatchModel,
    ExternalIdempotencyContract,
    ModelError,
    NormalizedOutcome,
    PublicationInboxModel,
    SimulatedCrash,
)


def digest(label: str) -> str:
    return "sha256:" + hashlib.sha256(label.encode("ascii")).hexdigest()


class PublicationInboxTests(unittest.TestCase):
    def setUp(self):
        self.model = PublicationInboxModel()
        self.payload = digest("payload-a")
        self.entry = self.model.commit_source_and_outbox(
            "source-a", 1, self.payload, "outbox-a", "message-a"
        )

    def test_source_and_outbox_repeat_is_idempotent_but_conflict_fails(self):
        repeated = self.model.commit_source_and_outbox(
            "source-a", 1, self.payload, "outbox-a", "message-a"
        )
        self.assertEqual(repeated, self.entry)
        with self.assertRaises(ModelError):
            self.model.commit_source_and_outbox(
                "source-a", 2, digest("different"), "outbox-b", "message-b"
            )

    def test_source_successor_requires_exact_predecessor_and_new_outbox(self):
        successor = self.model.commit_source_and_outbox(
            "source-a",
            2,
            digest("payload-b"),
            "outbox-b",
            "message-b",
            expected_revision=1,
        )
        self.assertEqual(successor.source.revision, 2)
        original_retry = self.model.commit_source_and_outbox(
            "source-a", 1, self.payload, "outbox-a", "message-a"
        )
        self.assertEqual(original_retry, self.entry)
        with self.assertRaises(ModelError):
            self.model.commit_source_and_outbox(
                "source-a",
                3,
                digest("payload-c"),
                "outbox-c",
                "message-c",
                expected_revision=1,
            )

    def test_crash_before_commit_leaves_attempt_only_then_retry_commits_once(self):
        with self.assertRaises(SimulatedCrash):
            self.model.process_message(
                "message-a",
                self.payload,
                "attempt-a",
                ConsumerFault.CRASH_BEFORE_COMMIT,
            )
        self.assertEqual(len(self.model.attempts), 1)
        self.assertEqual(self.model.commits, ())
        self.assertEqual(self.model.side_effect_count("message-a"), 0)
        commit = self.model.process_message("message-a", self.payload, "attempt-b")
        self.assertEqual(commit.source_watermark, "message-a")
        self.assertEqual(commit.successor.revision, 1)
        self.assertEqual(
            self.model.outbox_entry("consumer-outbox-message-a"),
            commit.generated_outbox,
        )
        self.assertEqual(commit.generated_outbox.payload_digest, self.payload)
        self.assertEqual(self.model.side_effect_count("message-a"), 1)

    def test_commit_before_response_loss_converges_without_duplicate_effect(self):
        with self.assertRaises(SimulatedCrash):
            self.model.process_message(
                "message-a",
                self.payload,
                "attempt-a",
                ConsumerFault.CRASH_AFTER_COMMIT_BEFORE_RESPONSE,
            )
        committed = self.model.commits[0]
        resolved = self.model.process_message("message-a", self.payload, "attempt-b")
        self.assertEqual(resolved, committed)
        self.assertEqual(
            self.model.outbox_entry("consumer-outbox-message-a"),
            committed.generated_outbox,
        )
        self.assertEqual(self.model.side_effect_count("message-a"), 1)

    def test_generated_outbox_conflict_prevents_entire_consumer_commit(self):
        self.model.commit_source_and_outbox(
            "source-b",
            1,
            digest("collision"),
            "consumer-outbox-message-a",
            "unrelated-message",
        )
        with self.assertRaises(ModelError):
            self.model.process_message("message-a", self.payload, "attempt-a")
        self.assertEqual(self.model.commits, ())
        self.assertEqual(self.model.side_effect_count("message-a"), 0)

    def test_same_message_with_different_digest_is_conflict(self):
        with self.assertRaises(ModelError):
            self.model.process_message("message-a", digest("different"), "attempt-a")
        self.assertEqual(self.model.attempts, ())
        self.assertEqual(self.model.side_effect_count("message-a"), 0)

    def test_attempt_identity_conflict_fails(self):
        with self.assertRaises(SimulatedCrash):
            self.model.process_message(
                "message-a",
                self.payload,
                "attempt-a",
                ConsumerFault.CRASH_BEFORE_COMMIT,
            )
        self.model.commit_source_and_outbox(
            "source-b", 1, digest("payload-b"), "outbox-b", "message-b"
        )
        with self.assertRaises(ModelError):
            self.model.process_message("message-b", digest("payload-b"), "attempt-a")

    def test_returned_facts_are_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            self.entry.payload_digest = digest("mutated")


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.model = DispatchModel()
        self.payload = digest("operation-payload")

    def test_possibly_dispatched_unknown_forbids_blind_retry(self):
        self.model.issue(
            "operation-a",
            self.payload,
            DispatchDisposition.POSSIBLY_DISPATCHED,
            NormalizedOutcome.UNKNOWN,
            "evidence-a",
        )
        self.assertFalse(self.model.retry_allowed("operation-a"))
        contract = ExternalIdempotencyContract("contract-a", "operation-a", self.payload)
        self.assertTrue(self.model.retry_allowed("operation-a", contract))
        wrong_payload = ExternalIdempotencyContract(
            "contract-b", "operation-a", digest("other")
        )
        wrong_operation = ExternalIdempotencyContract(
            "contract-c", "operation-b", self.payload
        )
        self.assertFalse(self.model.retry_allowed("operation-a", wrong_payload))
        self.assertFalse(self.model.retry_allowed("operation-a", wrong_operation))
        with self.assertRaises(ModelError):
            self.model.retry_allowed("operation-a", self.payload)

    def test_not_dispatched_allows_retry_but_claims_no_success(self):
        self.model.issue(
            "operation-a",
            self.payload,
            DispatchDisposition.NOT_DISPATCHED,
            NormalizedOutcome.UNKNOWN,
            "evidence-a",
        )
        self.assertTrue(self.model.retry_allowed("operation-a"))
        with self.assertRaises(ModelError):
            DispatchModel().issue(
                "operation-b",
                self.payload,
                DispatchDisposition.NOT_DISPATCHED,
                NormalizedOutcome.SUCCEEDED,
                "evidence-b",
            )

    def test_possibly_dispatched_cannot_claim_terminal_outcome(self):
        for outcome in (
            NormalizedOutcome.SUCCEEDED,
            NormalizedOutcome.FAILED,
            NormalizedOutcome.CANCELLED,
        ):
            with self.assertRaises(ModelError, msg=outcome.value):
                DispatchModel().issue(
                    "operation-a",
                    self.payload,
                    DispatchDisposition.POSSIBLY_DISPATCHED,
                    outcome,
                    "evidence-a",
                )

    def test_one_exact_reconciliation_successor_and_stale_cas_rejected(self):
        initial = self.model.issue(
            "operation-a",
            self.payload,
            DispatchDisposition.POSSIBLY_DISPATCHED,
            NormalizedOutcome.UNKNOWN,
            "evidence-a",
        )
        successor = self.model.reconcile(
            "operation-a",
            initial.revision,
            DispatchDisposition.DISPATCHED,
            NormalizedOutcome.SUCCEEDED,
            "evidence-b",
        )
        self.assertEqual(successor.predecessor_revision, initial.revision)
        with self.assertRaises(ModelError):
            self.model.reconcile(
                "operation-a",
                initial.revision,
                DispatchDisposition.DISPATCHED,
                NormalizedOutcome.FAILED,
                "evidence-c",
            )
        with self.assertRaises(ModelError):
            self.model.reconcile(
                "operation-a",
                successor.revision,
                DispatchDisposition.DISPATCHED,
                NormalizedOutcome.SUCCEEDED,
                "evidence-d",
            )
        self.assertEqual(self.model.current("operation-a"), successor)

    def test_reconciliation_expected_revision_is_strict_integer(self):
        initial = self.model.issue(
            "operation-a",
            self.payload,
            DispatchDisposition.POSSIBLY_DISPATCHED,
            NormalizedOutcome.UNKNOWN,
            "evidence-a",
        )
        for invalid in (True, 1.0, "1", 0, -1):
            with self.assertRaises(ModelError, msg=repr(invalid)):
                self.model.reconcile(
                    "operation-a",
                    invalid,
                    DispatchDisposition.DISPATCHED,
                    NormalizedOutcome.SUCCEEDED,
                    "evidence-b",
                )
        self.assertEqual(self.model.current("operation-a"), initial)

    def test_reconciliation_cannot_leave_same_unknown_state(self):
        initial = self.model.issue(
            "operation-a",
            self.payload,
            DispatchDisposition.POSSIBLY_DISPATCHED,
            NormalizedOutcome.UNKNOWN,
            "evidence-a",
        )
        with self.assertRaises(ModelError):
            self.model.reconcile(
                "operation-a",
                initial.revision,
                DispatchDisposition.POSSIBLY_DISPATCHED,
                NormalizedOutcome.UNKNOWN,
                "evidence-b",
            )
        self.assertEqual(self.model.current("operation-a"), initial)

    def test_duplicate_initial_and_untyped_enums_fail(self):
        self.model.issue(
            "operation-a",
            self.payload,
            DispatchDisposition.DISPATCHED,
            NormalizedOutcome.SUCCEEDED,
            "evidence-a",
        )
        with self.assertRaises(ModelError):
            self.model.issue(
                "operation-a",
                self.payload,
                DispatchDisposition.DISPATCHED,
                NormalizedOutcome.SUCCEEDED,
                "evidence-b",
            )
        with self.assertRaises(ModelError):
            DispatchModel().issue(
                "operation-b", self.payload, "dispatched", "succeeded", "evidence-b"
            )


if __name__ == "__main__":
    unittest.main()
