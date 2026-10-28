from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parents[2]
import sys
from unittest import mock

sys.path.insert(0, str(PACKAGE))
import execute_no_record_diagnostic as runner  # noqa: E402
import verify_no_record_diagnostic_unit as verifier  # noqa: E402


class VerifyNoRecordTests(unittest.TestCase):
    def test_candidate_tree_and_all_upstream_bindings_verify_without_envelope(self):
        verifier.verify(ROOT, expect_envelope=False)
        self.assertEqual(len(verifier.candidate_digests(ROOT)), 7)
        self.assertNotIn(verifier.RECORD_FILENAME, verifier.candidate_digests(ROOT))

    def test_envelope_round_trip_and_self_digest(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            verifier.verify(ROOT, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_exact_raw_byte_verifier_needs_no_final_marker(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        data = runner.canonical_json_bytes(document)
        verifier.verify_envelope_bytes(ROOT, data)
        self.assertFalse(marker.exists())

    def test_parsed_mapping_cannot_substitute_for_raw_bytes(self):
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        with self.assertRaises(verifier.VerificationError):
            verifier.validate_envelope_bytes(ROOT, document)

    def test_raw_byte_verifier_rejects_extra_field_and_noncanonical_bytes(self):
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        document["extra"] = "not allowed"
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_envelope_bytes(ROOT, runner.canonical_json_bytes(document))
        document.pop("extra")
        compact = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_envelope_bytes(ROOT, compact)

    def test_each_candidate_binding_mismatch_fails_raw_byte_verifier(self):
        original = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        for path in tuple(original["bindings"]["candidate"]["file_sha256"]):
            document = json.loads(json.dumps(original))
            document["bindings"]["candidate"]["file_sha256"][path] = "sha256:" + "0" * 64
            document["record_sha256"] = runner.digest(
                runner.canonical_json_bytes(document, omit_record_digest=True),
            )
            with self.subTest(path=path), self.assertRaises(verifier.VerificationError):
                verifier.verify_envelope_bytes(ROOT, runner.canonical_json_bytes(document))

    def test_each_exact_f3b1_binding_mismatch_fails_raw_byte_verifier(self):
        original = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        keys = (
            "helper_sha256", "contract_sha256", "runtime_lock_sha256", "verifier_sha256",
            "test_execute_sha256", "test_verify_sha256",
        )
        for key in keys:
            document = json.loads(json.dumps(original))
            document["bindings"]["f3b1"][key] = "sha256:" + "0" * 64
            document["record_sha256"] = runner.digest(
                runner.canonical_json_bytes(document, omit_record_digest=True),
            )
            with self.subTest(key=key), self.assertRaises(verifier.VerificationError):
                verifier.verify_envelope_bytes(ROOT, runner.canonical_json_bytes(document))

    def test_envelope_tamper_fails_closed(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        document["terminal"]["code"] = "unknown"
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_envelope_missing_field_fails_closed(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        document.pop("bindings")
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_envelope_reordered_fields_fails_canonical_boundary(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier)
        encoded = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"
        marker.write_bytes(encoded)
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_legacy_record_is_not_in_candidate_allowlist(self):
        legacy = PACKAGE / verifier.LEGACY_RECORD_FILENAME
        legacy.write_text("{}\n", encoding="utf-8")
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)
        finally:
            legacy.unlink(missing_ok=True)

    def test_preexisting_legacy_record_outside_namespace_is_ignored_and_unchanged(self):
        legacy = PACKAGE.parent / verifier.LEGACY_RECORD_FILENAME
        original = b'{"legacy":true}\n'
        legacy.write_bytes(original)
        try:
            verifier.verify(ROOT, expect_envelope=False)
            self.assertEqual(legacy.read_bytes(), original)
        finally:
            legacy.unlink(missing_ok=True)

    def test_candidate_digest_map_is_exact_and_prefixed(self):
        digests = verifier.candidate_digests(ROOT)
        self.assertEqual(set(digests), {f"{verifier.CANDIDATE_NAMESPACE}/{item}" for item in verifier.STATIC_FILES})
        self.assertTrue(all(value.startswith("sha256:") and len(value) == 71 for value in digests.values()))

    def test_duplicate_json_fields_are_rejected(self):
        with self.assertRaises(verifier.VerificationError):
            verifier.strict_json_loads(b'{"terminal": {}, "terminal": {}}')

    def test_duplicate_envelope_fields_are_rejected(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        marker.write_bytes(b'{"record_kind": "x", "record_kind": "y"}\n')
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_extra_candidate_path_fails_allowlist(self):
        extra = PACKAGE / "extra.txt"
        extra.write_text("unexpected\n", encoding="utf-8")
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)
        finally:
            extra.unlink(missing_ok=True)

    def test_symlink_candidate_file_fails_closed(self):
        target = PACKAGE / "README.md"
        moved = PACKAGE / "README.md.real"
        target.rename(moved)
        try:
            target.symlink_to(moved.name)
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)
        finally:
            target.unlink(missing_ok=True)
            moved.rename(target)

    def test_upstream_digest_drift_fails_closed(self):
        with mock.patch.object(verifier, "upstream_digests", return_value={"helper_sha256": "sha256:" + "0" * 64}):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)

    def test_each_upstream_digest_mismatch_fails_closed(self):
        expected = verifier.upstream_digests(ROOT)
        for key in expected:
            drifted = dict(expected)
            drifted[key] = "sha256:" + "0" * 64
            with self.subTest(key=key), mock.patch.object(verifier, "upstream_digests", return_value=drifted):
                with self.assertRaises(verifier.VerificationError):
                    verifier.verify(ROOT, expect_envelope=False)

    def test_f3a_and_r4_digest_mismatches_fail_closed(self):
        with mock.patch.object(verifier, "F3A_ARTIFACT_LOCK_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)
        with mock.patch.object(verifier, "R4_RUNNER_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)

    def test_r24_verifier_digest_mismatch_fails_closed(self):
        with mock.patch.object(verifier, "R24_VERIFIER_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_r24(ROOT)

    def test_candidate_namespace_substitution_fails_closed(self):
        with mock.patch.object(verifier, "CANDIDATE_NAMESPACE", "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r99"):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)

    def test_invalid_utf8_and_line_endings_fail_closed(self):
        target = PACKAGE / "README.md"
        original = target.read_bytes()
        try:
            target.write_bytes(original[:-1] + b"\r\n")
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)
            target.write_bytes(b"\xff\n")
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expect_envelope=False)
        finally:
            target.write_bytes(original)

    def test_r24_authority_tuple_is_not_git_dependent(self):
        verifier.verify_r24(ROOT)
        self.assertEqual(verifier.BLUEPRINT_REVISION, "veronica-blueprint-kernel-v1-revision-0024")
        self.assertTrue(verifier.ACCEPTANCE_RECORD_DIGEST.startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
