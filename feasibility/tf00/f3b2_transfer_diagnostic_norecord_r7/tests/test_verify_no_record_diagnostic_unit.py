from __future__ import annotations

import json
import hashlib
import os
import shutil
import tempfile
import types
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parents[2]
import sys
from unittest import mock

sys.path.insert(0, str(PACKAGE))
import execute_no_record_diagnostic as runner  # noqa: E402
import verify_no_record_diagnostic_unit as verifier  # noqa: E402

EXPECTED_MANIFEST_SHA256 = os.environ.get("TF00_R7_EXPECTED_MANIFEST_SHA256")
if EXPECTED_MANIFEST_SHA256 is None:
    raise RuntimeError("TF00_R7_EXPECTED_MANIFEST_SHA256 is required")


class VerifyNoRecordTests(unittest.TestCase):
    def _externally_bootstrap_verifier(self, root: Path):
        manifest_path = root / verifier.FROZEN_MANIFEST_PATH
        manifest_bytes = manifest_path.read_bytes()
        self.assertEqual(
            "sha256:" + hashlib.sha256(manifest_bytes).hexdigest(),
            EXPECTED_MANIFEST_SHA256,
        )
        document = json.loads(manifest_bytes.decode("utf-8"))
        verifier_path = f"{verifier.CANDIDATE_NAMESPACE}/verify_no_record_diagnostic_unit.py"
        expected = next(
            entry["sha256"] for entry in document["files"]
            if entry["path"] == verifier_path
        )
        source = (root / verifier_path).read_bytes()
        self.assertEqual("sha256:" + hashlib.sha256(source).hexdigest(), expected)
        module = types.ModuleType("_tf00_r7_externally_bootstrapped_verifier")
        module.__file__ = verifier_path
        code = compile(source, verifier_path, "exec", dont_inherit=True)
        exec(code, module.__dict__)
        return module

    def _copy_no_git_repository(self, parent: Path) -> Path:
        destination = parent / "repository"
        shutil.copytree(
            ROOT,
            destination,
            ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
        )
        self.assertFalse((destination / ".git").exists())
        return destination

    def _copy_r24(self, root: Path) -> Path:
        destination = root / verifier.R24_NAMESPACE
        destination.parent.mkdir(parents=True)
        shutil.copytree(ROOT / verifier.R24_NAMESPACE, destination)
        return destination

    @staticmethod
    def _substitute_member(data: bytes) -> bytes:
        changed = bytearray(data)
        for index, value in enumerate(changed[:-1]):
            if 65 <= value <= 90 or 97 <= value <= 122:
                changed[index] = ord("X") if value != ord("X") else ord("Y")
                return bytes(changed)
        raise AssertionError("member has no substitutable ASCII byte")

    @staticmethod
    def _refresh_acceptance_digest(data: bytes, r24_module) -> bytes:
        lines = data.decode("utf-8").splitlines()
        index = next(
            position for position, line in enumerate(lines)
            if line.startswith("declared_record_digest: ")
        )
        lines[index] = "declared_record_digest: SELF_REFERENCE_EXCLUDED"
        canonical = ("\n".join(lines) + "\n").encode("utf-8")
        stream = (
            r24_module.ACCEPTANCE_CANONICALIZATION.encode("ascii")
            + b"\0"
            + str(len(canonical)).encode("ascii")
            + b"\0"
            + canonical
        )
        lines[index] = "declared_record_digest: sha256:" + hashlib.sha256(stream).hexdigest()
        return ("\n".join(lines) + "\n").encode("utf-8")

    def test_candidate_tree_and_all_upstream_bindings_verify_without_envelope(self):
        verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
        self.assertEqual(len(verifier.candidate_digests(ROOT, EXPECTED_MANIFEST_SHA256)), 7)
        self.assertNotIn(verifier.RECORD_FILENAME, verifier.candidate_digests(ROOT, EXPECTED_MANIFEST_SHA256))

    def test_external_bootstrap_loads_only_authenticated_verifier_bytes(self):
        bootstrapped = self._externally_bootstrap_verifier(ROOT)
        bootstrapped.verify(
            ROOT,
            expected_manifest_sha256=EXPECTED_MANIFEST_SHA256,
            expect_envelope=False,
        )

    def test_external_bootstrap_rejects_verifier_drift_before_compile(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            target = copied_root / verifier.CANDIDATE_NAMESPACE / "verify_no_record_diagnostic_unit.py"
            target.write_bytes(target.read_bytes() + b"# pre-load drift\n")
            with self.assertRaises(AssertionError):
                self._externally_bootstrap_verifier(copied_root)

    def test_envelope_round_trip_and_self_digest(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_exact_raw_byte_verifier_needs_no_final_marker(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        data = runner.canonical_json_bytes(document)
        verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, data)
        self.assertFalse(marker.exists())

    def test_parsed_mapping_cannot_substitute_for_raw_bytes(self):
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        with self.assertRaises(verifier.VerificationError):
            verifier.validate_envelope_bytes(ROOT, document, EXPECTED_MANIFEST_SHA256)

    def test_raw_byte_verifier_rejects_extra_field_and_noncanonical_bytes(self):
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        document["extra"] = "not allowed"
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, runner.canonical_json_bytes(document))
        document.pop("extra")
        compact = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, compact)

    def test_each_candidate_binding_mismatch_fails_raw_byte_verifier(self):
        original = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        for path in tuple(original["bindings"]["candidate"]["file_sha256"]):
            document = json.loads(json.dumps(original))
            document["bindings"]["candidate"]["file_sha256"][path] = "sha256:" + "0" * 64
            document["record_sha256"] = runner.digest(
                runner.canonical_json_bytes(document, omit_record_digest=True),
            )
            with self.subTest(path=path), self.assertRaises(verifier.VerificationError):
                verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, runner.canonical_json_bytes(document))

    def test_each_exact_f3b1_binding_mismatch_fails_raw_byte_verifier(self):
        original = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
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
                verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, runner.canonical_json_bytes(document))

    def test_each_remaining_upstream_binding_stale_or_substituted_fails(self):
        original = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        keys = {
            "r24": tuple(original["bindings"]["r24"]),
            "f3a": tuple(original["bindings"]["f3a"]),
            "r4": tuple(original["bindings"]["r4"]),
        }
        for group, members in keys.items():
            for key in members:
                document = json.loads(json.dumps(original))
                value = document["bindings"][group][key]
                document["bindings"][group][key] = value + 1 if type(value) is int else "stale-substitution"
                document["record_sha256"] = runner.digest(
                    runner.canonical_json_bytes(document, omit_record_digest=True),
                )
                with self.subTest(group=group, key=key), self.assertRaises(
                    verifier.VerificationError,
                ):
                    verifier.verify_envelope_bytes(ROOT, EXPECTED_MANIFEST_SHA256, runner.canonical_json_bytes(document))

    def test_envelope_tamper_fails_closed(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        document["terminal"]["code"] = "unknown"
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_envelope_missing_field_fails_closed(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        document.pop("bindings")
        marker.write_bytes(runner.canonical_json_bytes(document))
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_envelope_reordered_fields_fails_canonical_boundary(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        document = runner._build_envelope(ROOT, runner._terminal_for_stage("preflight"), verifier, EXPECTED_MANIFEST_SHA256)
        encoded = json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"
        marker.write_bytes(encoded)
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_legacy_record_is_not_in_candidate_allowlist(self):
        legacy = PACKAGE / verifier.LEGACY_RECORD_FILENAME
        legacy.write_text("{}\n", encoding="utf-8")
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
        finally:
            legacy.unlink(missing_ok=True)

    def test_preexisting_legacy_record_outside_namespace_is_ignored_and_unchanged(self):
        legacy = PACKAGE.parent / verifier.LEGACY_RECORD_FILENAME
        original = b'{"legacy":true}\n'
        legacy.write_bytes(original)
        try:
            verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
            self.assertEqual(legacy.read_bytes(), original)
        finally:
            legacy.unlink(missing_ok=True)

    def test_candidate_digest_map_is_exact_and_prefixed(self):
        digests = verifier.candidate_digests(ROOT, EXPECTED_MANIFEST_SHA256)
        self.assertEqual(set(digests), {f"{verifier.CANDIDATE_NAMESPACE}/{item}" for item in verifier.STATIC_FILES})
        self.assertTrue(all(value.startswith("sha256:") and len(value) == 71 for value in digests.values()))

    def test_complete_no_git_copy_rejects_each_candidate_file_drift(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            verifier.verify(
                copied_root,
                expected_manifest_sha256=EXPECTED_MANIFEST_SHA256,
                expect_envelope=False,
            )
            for relative in verifier.STATIC_FILES:
                target = copied_root / verifier.CANDIDATE_NAMESPACE / relative
                original = target.read_bytes()
                target.write_bytes(original + b"# frozen-manifest drift\n")
                try:
                    with self.subTest(relative=relative), self.assertRaises(
                        verifier.VerificationError,
                    ):
                        verifier.verify(
                            copied_root,
                            expected_manifest_sha256=EXPECTED_MANIFEST_SHA256,
                            expect_envelope=False,
                        )
                finally:
                    target.write_bytes(original)

    def test_no_git_manifest_byte_drift_and_current_tree_regeneration_fail(self):
        with tempfile.TemporaryDirectory() as name:
            copied_root = self._copy_no_git_repository(Path(name))
            manifest_path = copied_root / verifier.FROZEN_MANIFEST_PATH
            original_manifest = manifest_path.read_bytes()
            manifest_path.write_bytes(original_manifest + b" \n")
            with self.assertRaises(verifier.VerificationError):
                verifier.authenticate_frozen_manifest(copied_root, EXPECTED_MANIFEST_SHA256)

            manifest_path.write_bytes(original_manifest)
            target = copied_root / verifier.CANDIDATE_NAMESPACE / "README.md"
            target.write_bytes(target.read_bytes() + b"# forged current tree\n")
            document = verifier.strict_json_loads(original_manifest)
            readme_path = f"{verifier.CANDIDATE_NAMESPACE}/README.md"
            for entry in document["files"]:
                if entry["path"] == readme_path:
                    entry["sha256"] = "sha256:" + verifier.sha256_bytes(target.read_bytes())
            forged_manifest = verifier.canonical_json_bytes(document)
            manifest_path.write_bytes(forged_manifest)
            self.assertNotEqual(
                "sha256:" + verifier.sha256_bytes(forged_manifest),
                EXPECTED_MANIFEST_SHA256,
            )
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(
                    copied_root,
                    expected_manifest_sha256=EXPECTED_MANIFEST_SHA256,
                    expect_envelope=False,
                )

    def test_no_git_manifest_filesystem_boundary_is_exact(self):
        variants = ("missing", "alternate", "symlink", "directory", "multi-link")
        for variant in variants:
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as name:
                copied_root = self._copy_no_git_repository(Path(name))
                manifest_path = copied_root / verifier.FROZEN_MANIFEST_PATH
                held = manifest_path.with_name(manifest_path.name + ".held")
                if variant == "missing":
                    manifest_path.unlink()
                elif variant == "alternate":
                    manifest_path.rename(held)
                elif variant == "symlink":
                    manifest_path.rename(held)
                    manifest_path.symlink_to(held.name)
                elif variant == "directory":
                    manifest_path.rename(held)
                    manifest_path.mkdir()
                else:
                    manifest_path.rename(held)
                    os.link(held, manifest_path)
                with self.assertRaises(verifier.VerificationError):
                    verifier.authenticate_frozen_manifest(
                        copied_root, EXPECTED_MANIFEST_SHA256,
                    )

    def test_authenticated_manifest_parser_rejects_schema_and_path_matrix(self):
        original = verifier._controlled_manifest_bytes(ROOT)
        verifier.authenticate_frozen_manifest(ROOT, EXPECTED_MANIFEST_SHA256)
        base = verifier.strict_json_loads(original)
        variants = {}

        extra = json.loads(json.dumps(base))
        extra["extra"] = True
        variants["extra-field"] = verifier.canonical_json_bytes(extra)
        missing = json.loads(json.dumps(base))
        missing.pop("candidate_namespace")
        variants["missing-field"] = verifier.canonical_json_bytes(missing)
        schema = json.loads(json.dumps(base))
        schema["schema_version"] = 2
        variants["schema-version"] = verifier.canonical_json_bytes(schema)
        namespace = json.loads(json.dumps(base))
        namespace["candidate_namespace"] += "-substituted"
        variants["namespace"] = verifier.canonical_json_bytes(namespace)
        missing_entry = json.loads(json.dumps(base))
        missing_entry["files"].pop()
        variants["missing-entry"] = verifier.canonical_json_bytes(missing_entry)
        extra_entry = json.loads(json.dumps(base))
        extra_entry["files"].append(dict(extra_entry["files"][-1]))
        variants["extra-entry"] = verifier.canonical_json_bytes(extra_entry)
        duplicate = json.loads(json.dumps(base))
        duplicate["files"][1] = dict(duplicate["files"][0])
        variants["duplicate-entry"] = verifier.canonical_json_bytes(duplicate)
        reordered = json.loads(json.dumps(base))
        reordered["files"][0], reordered["files"][1] = (
            reordered["files"][1], reordered["files"][0],
        )
        variants["reordered-entry"] = verifier.canonical_json_bytes(reordered)
        for label, path in {
            "absolute-path": "/tmp/substituted",
            "dot-segment": f"{verifier.CANDIDATE_NAMESPACE}/../README.md",
            "path-substitution": f"{verifier.CANDIDATE_NAMESPACE}/SUBSTITUTED.md",
        }.items():
            document = json.loads(json.dumps(base))
            document["files"][0]["path"] = path
            variants[label] = verifier.canonical_json_bytes(document)
        malformed_digest = json.loads(json.dumps(base))
        malformed_digest["files"][0]["sha256"] = "sha256:not-a-digest"
        variants["malformed-digest"] = verifier.canonical_json_bytes(malformed_digest)

        for label, data in variants.items():
            with self.subTest(label=label), self.assertRaises(verifier.VerificationError):
                verifier.parse_frozen_manifest_bytes(data)

    def test_authenticated_manifest_parser_rejects_byte_matrix(self):
        original = verifier._controlled_manifest_bytes(ROOT)
        document = verifier.strict_json_loads(original)
        duplicate_key = original.replace(
            b'  "schema_version": 1\n',
            b'  "schema_version": 1,\n  "schema_version": 1\n',
            1,
        )
        variants = {
            "invalid-utf8": b"\xff\n",
            "crlf": original.replace(b"\n", b"\r\n", 1),
            "nul": original[:-1] + b"\x00\n",
            "noncanonical": json.dumps(document, separators=(",", ":")).encode("utf-8") + b"\n",
            "duplicate-key": duplicate_key,
            "missing-final-lf": original[:-1],
            "extra-final-lf": original + b"\n",
        }
        for label, data in variants.items():
            with self.subTest(label=label), self.assertRaises(verifier.VerificationError):
                verifier.parse_frozen_manifest_bytes(data)

    def test_duplicate_json_fields_are_rejected(self):
        with self.assertRaises(verifier.VerificationError):
            verifier.strict_json_loads(b'{"terminal": {}, "terminal": {}}')

    def test_duplicate_envelope_fields_are_rejected(self):
        marker = PACKAGE / verifier.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        marker.write_bytes(b'{"record_kind": "x", "record_kind": "y"}\n')
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=True)
        finally:
            marker.unlink(missing_ok=True)

    def test_extra_candidate_path_fails_allowlist(self):
        extra = PACKAGE / "extra.txt"
        extra.write_text("unexpected\n", encoding="utf-8")
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
        finally:
            extra.unlink(missing_ok=True)

    def test_symlink_candidate_file_fails_closed(self):
        target = PACKAGE / "README.md"
        moved = PACKAGE / "README.md.real"
        target.rename(moved)
        try:
            target.symlink_to(moved.name)
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
        finally:
            target.unlink(missing_ok=True)
            moved.rename(target)

    def test_upstream_digest_drift_fails_closed(self):
        with mock.patch.object(verifier, "upstream_digests", return_value={"helper_sha256": "sha256:" + "0" * 64}):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_each_upstream_digest_mismatch_fails_closed(self):
        expected = verifier.upstream_digests(ROOT)
        for key in expected:
            drifted = dict(expected)
            drifted[key] = "sha256:" + "0" * 64
            with self.subTest(key=key), mock.patch.object(verifier, "upstream_digests", return_value=drifted):
                with self.assertRaises(verifier.VerificationError):
                    verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_f3a_and_r4_runner_digest_mismatches_fail_closed(self):
        with mock.patch.object(verifier, "F3A_ARTIFACT_LOCK_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
        with mock.patch.object(verifier, "R4_RUNNER_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_r4_lock_digest_mismatch_fails_closed_independently(self):
        with mock.patch.object(verifier, "R4_LOCK_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_r24_verifier_digest_mismatch_fails_closed(self):
        with mock.patch.object(verifier, "R24_VERIFIER_SHA256", "0" * 64):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_r24(ROOT)

    def test_each_r24_canonical_member_substitution_fails_no_git_verification(self):
        source_verifier = ROOT / verifier.R24_NAMESPACE / "verify_revision.py"
        r24 = verifier.load_module(
            source_verifier, "_tf00_r24_matrix", verifier.R24_VERIFIER_SHA256,
        )
        with tempfile.TemporaryDirectory() as name:
            copied = self._copy_r24(Path(name))
            for member in r24.MEMBER_FILENAMES:
                target = copied / member
                original = target.read_bytes()
                target.write_bytes(self._substitute_member(original))
                try:
                    with self.subTest(member=member), self.assertRaises(
                        verifier.VerificationError,
                    ):
                        verifier.verify_r24(Path(name))
                finally:
                    target.write_bytes(original)

    def test_r24_missing_and_extra_member_fail_exact_tree(self):
        source_verifier = ROOT / verifier.R24_NAMESPACE / "verify_revision.py"
        r24 = verifier.load_module(
            source_verifier, "_tf00_r24_tree_matrix", verifier.R24_VERIFIER_SHA256,
        )
        with tempfile.TemporaryDirectory() as name:
            copied = self._copy_r24(Path(name))
            target = copied / r24.MEMBER_FILENAMES[0]
            held = Path(name) / target.name
            target.rename(held)
            try:
                with self.assertRaises(verifier.VerificationError):
                    verifier.verify_r24(Path(name))
            finally:
                held.rename(target)
            extra = copied / "EXTRA.md"
            extra.write_text("extra\n", encoding="utf-8")
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_r24(Path(name))

    def test_each_r24_adr_acceptance_binding_substitution_fails(self):
        source_verifier = ROOT / verifier.R24_NAMESPACE / "verify_revision.py"
        r24 = verifier.load_module(
            source_verifier, "_tf00_r24_adr_matrix", verifier.R24_VERIFIER_SHA256,
        )
        with tempfile.TemporaryDirectory() as name:
            copied = self._copy_r24(Path(name))
            record = copied / "ACCEPTANCE_RECORD"
            original = record.read_text(encoding="utf-8")
            for identity in r24.ADR_IDENTITIES:
                prefix = f"adr_decision_revision: {identity} "
                self.assertIn(prefix, original)
                changed = original.replace(
                    prefix + next(
                        line.removeprefix(prefix) for line in original.splitlines()
                        if line.startswith(prefix)
                    ),
                    prefix + "sha256:" + "0" * 64,
                    1,
                )
                record.write_text(changed, encoding="utf-8")
                try:
                    with self.subTest(identity=identity), self.assertRaises(
                        verifier.VerificationError,
                    ):
                        verifier.verify_r24(Path(name))
                finally:
                    record.write_text(original, encoding="utf-8")

    def test_r24_acceptance_authority_id_digest_and_blueprint_digest_matrix(self):
        source_verifier = ROOT / verifier.R24_NAMESPACE / "verify_revision.py"
        r24 = verifier.load_module(
            source_verifier, "_tf00_r24_acceptance_matrix", verifier.R24_VERIFIER_SHA256,
        )
        with tempfile.TemporaryDirectory() as name:
            copied = self._copy_r24(Path(name))
            record = copied / "ACCEPTANCE_RECORD"
            original = record.read_bytes()
            substitutions = {
                "authority": original.replace(
                    b"authority_id: veronica-repository-owner",
                    b"authority_id: substituted-owner",
                    1,
                ),
                "record-id": original.replace(
                    verifier.ACCEPTANCE_RECORD_ID.encode("ascii"),
                    b"substituted-record-id",
                    1,
                ),
            }
            for label, changed in substitutions.items():
                record.write_bytes(self._refresh_acceptance_digest(changed, r24))
                try:
                    with self.subTest(label=label), self.assertRaises(
                        verifier.VerificationError,
                    ):
                        verifier.verify_r24(Path(name))
                finally:
                    record.write_bytes(original)

            changed_digest = original.replace(
                verifier.ACCEPTANCE_RECORD_DIGEST.encode("ascii"),
                ("sha256:" + "0" * 64).encode("ascii"),
                1,
            )
            record.write_bytes(changed_digest)
            try:
                with self.assertRaises(verifier.VerificationError):
                    verifier.verify_r24(Path(name))
            finally:
                record.write_bytes(original)

            with mock.patch.object(verifier, "BLUEPRINT_DIGEST", "sha256:" + "0" * 64):
                with self.assertRaises(verifier.VerificationError):
                    verifier.verify_r24(Path(name))

    def test_candidate_namespace_substitution_fails_closed(self):
        with mock.patch.object(verifier, "CANDIDATE_NAMESPACE", "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r99"):
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)

    def test_invalid_utf8_and_line_endings_fail_closed(self):
        target = PACKAGE / "README.md"
        original = target.read_bytes()
        try:
            target.write_bytes(original[:-1] + b"\r\n")
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
            target.write_bytes(b"\xff\n")
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(ROOT, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256, expect_envelope=False)
        finally:
            target.write_bytes(original)

    def test_r24_authority_tuple_is_not_git_dependent(self):
        verifier.verify_r24(ROOT)
        self.assertEqual(verifier.BLUEPRINT_REVISION, "veronica-blueprint-kernel-v1-revision-0024")
        self.assertTrue(verifier.ACCEPTANCE_RECORD_DIGEST.startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
