from __future__ import annotations

import sys
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
import verify_transfer_diagnostic_unit as verifier  # noqa: E402


class VerifyTransferDiagnosticTests(unittest.TestCase):
    def test_candidate_namespace_is_static_and_record_absent(self):
        root = Path(__file__).resolve().parents[4]
        verifier.verify(root, expect_record=False)
        self.assertFalse((PACKAGE / verifier.RECORD_FILENAME).exists())

    def test_immutable_upstream_digests_are_recomputed(self):
        root = Path(__file__).resolve().parents[4]
        self.assertEqual(
            verifier.upstream_digests(root),
            {
                "helper_sha256": verifier.F3B1_HELPER_SHA256,
                "contract_sha256": verifier.F3B1_CONTRACT_SHA256,
                "runtime_lock_sha256": verifier.F3B1_RUNTIME_LOCK_SHA256,
                "verifier_sha256": verifier.F3B1_VERIFIER_SHA256,
                "test_acquire_sha256": verifier.F3B1_TEST_ACQUIRE_SHA256,
                "test_verify_sha256": verifier.F3B1_TEST_VERIFY_SHA256,
            },
        )

    def test_canonical_digest_basis_is_fixed(self):
        self.assertEqual(verifier.RECORD_KIND, "tf00-f3b2-transfer-failure-v1")
        self.assertEqual(
            verifier.canonical_json_bytes({"record_sha256": "x", "value": 1}, omit_record_digest=True),
            b'{\n  "value": 1\n}\n',
        )

    def test_phase_event_shape_is_closed(self):
        class Helper:
            class PhaseTrace:
                def __init__(self):
                    self.events = []

                def valid(self):
                    return self.events == [
                        {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}
                    ]

        event = [{"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}]
        self.assertEqual(verifier.validate_phase_events(Helper, event), event)
        with self.assertRaises(verifier.VerificationError):
            verifier.validate_phase_events(Helper, [{"scope": "run", "phase": "preflight"}])


if __name__ == "__main__":
    unittest.main()
