from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
import verify_transfer_diagnostic_unit as verifier  # noqa: E402


class VerifyTransferDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[4]

    def test_candidate_namespace_is_exact_and_record_absent(self):
        verifier.verify(self.root, expect_record=False)
        self.assertFalse((self.root / verifier.CANDIDATE_NAMESPACE / verifier.RECORD_FILENAME).exists())

    def test_cli_requires_explicit_record_expectation(self):
        self.assertNotEqual(verifier.main(["--root", str(self.root)]), 0)
        self.assertEqual(verifier.main(["--root", str(self.root), "--record", "absent"]), 0)

    def test_authoritative_r24_verifier_and_tuple_are_consumed(self):
        with mock.patch.object(verifier, "verify_r24", wraps=verifier.verify_r24) as verify_r24:
            verifier.verify(self.root, expect_record=False)
            verify_r24.assert_called_once()

    def test_transfer_verifier_rejects_archive_runtime_dependency_cleanup_scopes(self):
        helper = verifier.load_module(self.root / verifier.HELPER_NAMESPACE / "acquire_runtime.py", "_scope_helper", verifier.F3B1_HELPER_SHA256)
        lock = helper.load_artifact_lock(self.root)
        events = [{"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}]
        for scope, phase in (("archive", "archive-inspection"), ("runtime", "runtime-probe"), ("dependency", "dependency-probe"), ("cleanup", "cleanup")):
            with self.subTest(scope=scope):
                invalid = events + [{"scope": scope, "item_ordinal": 0, "hop_ordinal": 0, "phase": phase}]
                with self.assertRaises(verifier.VerificationError):
                    verifier.validate_phase_events(helper, invalid, lock)

    def test_transfer_verifier_rejects_ordinal_above_locked_set(self):
        helper = verifier.load_module(self.root / verifier.HELPER_NAMESPACE / "acquire_runtime.py", "_ordinal_helper", verifier.F3B1_HELPER_SHA256)
        lock = helper.load_artifact_lock(self.root)
        events = [{"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}]
        for ordinal in range(7):
            events.extend([
                {"scope": "artifact", "item_ordinal": ordinal, "hop_ordinal": 0, "phase": "connect"},
                {"scope": "artifact", "item_ordinal": ordinal, "hop_ordinal": 0, "phase": "request"},
                {"scope": "artifact", "item_ordinal": ordinal, "hop_ordinal": 0, "phase": "response-headers"},
                {"scope": "artifact", "item_ordinal": ordinal, "hop_ordinal": 0, "phase": "response-body"},
                {"scope": "artifact", "item_ordinal": ordinal, "hop_ordinal": 0, "phase": "artifact-validation"},
            ])
        events.append({"scope": "artifact", "item_ordinal": 7, "hop_ordinal": 0, "phase": "connect"})
        with self.assertRaises(verifier.VerificationError):
            verifier.validate_phase_events(helper, events, lock)

    def test_phase_matrix_rejects_skip_duplicate_backward_and_malformed_events(self):
        helper = verifier.load_module(self.root / verifier.HELPER_NAMESPACE / "acquire_runtime.py", "_matrix_helper", verifier.F3B1_HELPER_SHA256)
        lock = helper.load_artifact_lock(self.root)
        base = [
            {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "connect"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "request"},
        ]
        invalids = [
            base[:1] + [dict(base[1], phase="response-body")],
            base + [base[-1]],
            [base[0], dict(base[1], item_ordinal=2)],
            [base[0], dict(base[1], hop_ordinal=True)],
            [base[0], {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "connect", "url": "https://x"}],
        ]
        for invalid in invalids:
            with self.assertRaises(verifier.VerificationError):
                verifier.validate_phase_events(helper, invalid, lock)

    def test_r24_tamper_is_fail_closed(self):
        path = self.root / verifier.R24_NAMESPACE / "README.md"
        original = path.read_bytes()
        try:
            path.write_bytes(original + b"tamper\n")
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(self.root, expect_record=False)
        finally:
            path.write_bytes(original)

    def test_candidate_digest_and_missing_path_tamper_are_fail_closed(self):
        path = self.root / verifier.CANDIDATE_NAMESPACE / "README.md"
        original = path.read_bytes()
        record_path = self.root / verifier.CANDIDATE_NAMESPACE / verifier.RECORD_FILENAME
        helper = verifier.load_module(self.root / verifier.HELPER_NAMESPACE / "acquire_runtime.py", "_candidate_digest_helper", verifier.F3B1_HELPER_SHA256)
        import execute_transfer_diagnostic as runner
        trace = {"events": [
            {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "connect"},
        ]}
        failure = {"artifact_id": "temporal-cli-1.8.2-darwin-arm64", "initial_host": "github.com", "phase": "connect", "code": "io-error", "cleanup_complete": False}
        record = runner.build_failure_record(self.root, helper, verifier, trace, failure)
        record_path.write_bytes(verifier.canonical_json_bytes(record))
        try:
            path.write_bytes(original + b"tamper\n")
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(self.root, expect_record=True)
        finally:
            path.write_bytes(original)
            record_path.unlink()
        contract = self.root / verifier.CANDIDATE_NAMESPACE / "FAILURE_PHASE_CONTRACT.md"
        saved = contract.read_bytes()
        contract.unlink()
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(self.root, expect_record=False)
        finally:
            contract.write_bytes(saved)

    def test_record_shape_tamper_and_observation_status_are_rejected(self):
        root = self.root
        helper = verifier.load_module(root / verifier.HELPER_NAMESPACE / "acquire_runtime.py", "_record_shape_helper", verifier.F3B1_HELPER_SHA256)
        import execute_transfer_diagnostic as runner
        trace = {"events": [
            {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "connect"},
        ]}
        failure = {"artifact_id": "temporal-cli-1.8.2-darwin-arm64", "initial_host": "github.com", "phase": "connect", "code": "io-error", "cleanup_complete": False}
        record = runner.build_failure_record(root, helper, verifier, trace, failure)
        path = root / verifier.CANDIDATE_NAMESPACE / verifier.RECORD_FILENAME
        path.write_bytes(verifier.canonical_json_bytes(record))
        try:
            verifier.verify(root, expect_record=True)
            tampered = dict(record)
            tampered["observation_status"] = "present"
            path.write_bytes(verifier.canonical_json_bytes(tampered))
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(root, expect_record=True)
        finally:
            path.unlink()

    def test_extra_candidate_path_and_observation_like_path_are_rejected(self):
        package = self.root / verifier.CANDIDATE_NAMESPACE
        extra = package / "DEV_SERVER_OBSERVATION.json"
        extra.write_text("{}\n", encoding="utf-8")
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(self.root, expect_record=False)
        finally:
            extra.unlink()

    def test_no_git_projection_does_not_change_verification_inputs(self):
        self.assertNotIn("git", verifier.verify.__code__.co_names)
        self.assertNotIn("subprocess", verifier.verify.__code__.co_names)

    def test_canonical_json_and_digest_basis_are_fixed(self):
        encoded = verifier.canonical_json_bytes({"record_sha256": "ignored", "value": 1}, omit_record_digest=True)
        self.assertEqual(encoded, b'{\n  "value": 1\n}\n')
        self.assertEqual(verifier.RECORD_KIND, "tf00-f3b2-transfer-failure-v3")


if __name__ == "__main__":
    unittest.main()
